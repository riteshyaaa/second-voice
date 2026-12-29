"""Personal context retrieval + transparent learning (no silent training).

Learning kinds: vocab | language | correction | pattern | rejection.
Rejections are stored ONLY when user_preferences.save_rejections is true and
never become automatic negative rules — they are shown for review.
"""
import re
import hashlib
import json
import unicodedata
from collections import Counter

from sqlalchemy.orm import Session

from .. import models

STOP = {"the", "a", "an", "to", "i", "me", "my", "please", "hai", "aur", "hai,"}


def normalize_term(term: str) -> str:
    return re.sub(r"\s+", " ", term.strip().lower())


def _word_pairs(correction: models.Correction) -> list[tuple[str, str]]:
    """Only compare aligned words. Preserve punctuation in the actual message."""
    def words(text: str):
        return [w.strip(".,!?।…“”\"()") for w in text.split()]

    left, right = words(correction.original_text), words(correction.corrected_text)
    if len(left) != len(right) or len(left) > 64:
        return []
    return [(a.lower(), b) for a, b in zip(left, right)
            if a.lower() != b.lower() and 1 < len(a) <= 80 and 0 < len(b) <= 80]


def context_allowed(db: Session, user_id: int, cloud: bool = False) -> bool:
    prefs = db.get(models.UserPreference, user_id)
    return (prefs is None or prefs.use_personalization) and (not cloud or bool(prefs and prefs.cloud_personalization))


def approved_corrections(db: Session, user_id: int):
    return db.query(models.Correction).filter(
        models.Correction.user_id == user_id, models.Correction.provenance == "user-approved",
        models.Correction.kind.in_(["edit", "accept"])).order_by(models.Correction.id.desc()).limit(256).all()


def approved_vocab(db: Session, user_id: int):
    return db.query(models.VocabularyEntry).filter(
        models.VocabularyEntry.user_id == user_id, models.VocabularyEntry.status == "approved",
        models.VocabularyEntry.source == "user-approved").order_by(
        models.VocabularyEntry.times_used.desc(), models.VocabularyEntry.id.desc()).limit(256).all()


def bounded_terms(terms):
    result, seen, size = [], set(), 0
    for term in terms:
        term = " ".join(term.split())[:200]
        if not term or term.casefold() in seen or size + len(term) > 1000:
            continue
        result.append(term)
        seen.add(term.casefold())
        size += len(term)
        if len(result) == 20:
            break
    return result


def asr_vocabulary(db: Session, user_id: int, language: str, keywords: list[str], cloud: bool = False,
                   *, local_hints: bool = False):
    """Bounded deterministic biasing, not measured acoustic adaptation.

    Before a transcript exists, rank by selected language, explicit keyword
    overlap, then approved use count and recency. Never infer words from audio.
    """
    explicit = bounded_terms(keywords)
    if not context_allowed(db, user_id, cloud):
        return explicit
    tokens = set(" ".join(explicit).casefold().split())
    entries = [e for e in approved_vocab(db, user_id)
               if language == "auto" or _lang_match(e.language, language)]
    entries.sort(key=lambda e: (-len(set(e.normalized.split()) & tokens), -e.times_used, -e.id))
    learned = []
    if local_hints and not cloud:
        from .reconstruction_service import spelling_choice
        for pattern in reusable_patterns(db, user_id)[:50]:
            src, dst = pattern["from"], pattern["to"]
            if (pattern["count"] < 2 or pattern["ambiguous"] or src in STOP or dst.lower() in STOP
                    or len(src) < 3 or len(dst) > 40 or not spelling_choice(src, src, dst)):
                continue
            learned.append(dst)
            if len(learned) >= 5:
                break
    return bounded_terms(explicit + [e.term for e in entries] + learned)


def vocab_map(db: Session, user_id: int) -> dict[str, str]:
    """Approved spellings as {variant -> canonical}.

    Covers the core example: user corrects "Arav" → "Aarav" ten times; the
    correction rows yield alias {"arav": "Aarav"} so the next "Arav" is
    offered as "Aarav" — still rejectable by the user."""
    if not context_allowed(db, user_id):
        return {}
    mapping = {e.normalized: e.term for e in approved_vocab(db, user_id)}
    for pattern in reusable_patterns(db, user_id):
        mapping.setdefault(pattern["from"], pattern["to"])
    return mapping


def upsert_vocab(db: Session, user_id: int, term: str, language: str, category: str = "word") -> models.VocabularyEntry:
    norm = normalize_term(term)
    if not norm:
        from fastapi import HTTPException
        raise HTTPException(422, "Vocabulary must not be blank")
    existing = (
        db.query(models.VocabularyEntry)
        .filter(models.VocabularyEntry.user_id == user_id, models.VocabularyEntry.normalized == norm)
        .first()
    )
    if existing:
        existing.times_used += 1
        return existing
    entry = models.VocabularyEntry(user_id=user_id, term=term.strip(), normalized=norm, language=language, category=category, times_used=1)
    db.add(entry)
    db.flush()
    db.add(models.LearningEvent(user_id=user_id, kind="vocab",
                                detail={"entry_id": entry.id, "term": entry.term, "language": language}))
    return entry


def learn_correction_pattern(db: Session, user_id: int, original: str, suggested: str, corrected: str, correction_id: int | None = None) -> None:
    """Record reusable correction patterns (word-level swaps seen repeatedly)."""
    o, c = original.lower().split(), corrected.lower().split()
    if len(o) == len(c):
        swaps = [(a, b) for a, b in zip(o, c) if a != b][:3]
        for frm, to in swaps:
            if frm in STOP or to in STOP:
                continue
            db.add(models.LearningEvent(user_id=user_id, kind="correction",
                                        detail={"from": frm, "to": to, "context": corrected[:200], "correction_id": correction_id}))
    # pattern: repeated user phrasing
    db.add(models.LearningEvent(user_id=user_id, kind="pattern", detail={"phrase": corrected[:200], "correction_id": correction_id}))


def recognition_patterns(db: Session, user_id: int, limit: int = 20, *, isolated=False) -> list[dict]:
    """Recurring speaker-specific recognition-error patterns (Phase 5).

    Built ONLY from user-approved corrections: Correction rows (explicit
    saves) plus LearningEvent correction details (user-approved patterns).
    {from, to, count, sources[]}. A `from` with several distinct `to`
    readings is flagged ambiguous (candidate for clarification, Phase 8).
    No audio analysis, no medical inference — just counted user edits.
    """
    if not context_allowed(db, user_id):
        return []
    counts: dict[tuple[str, str], dict] = {}

    def valid(frm: str, to: str) -> bool:
        return bool(frm and to and frm != to and len(frm) > 1)

    # Counts come from Correction rows (one per explicit user save), so
    # `count` means "times the user made this correction". LearningEvents
    # only add a "pattern" source label — counting both would double every
    # save, since _learn writes a Correction row and its pattern events
    # together.
    def bucket(frm: str, to: str, source: str, count: int = 1):
        # Key case-insensitively: LearningEvents store lowercased `to`
        # while Corrections keep user casing ("aarav" vs "Aarav").
        # Display prefers the user's own casing.
        key = (frm.lower(), to.lower())
        if key not in counts and count == 0:
            return  # pattern-only leftover with no Correction row: not countable
        e = counts.setdefault(key, {"from": frm.lower(), "to": to, "count": 0, "sources": []})
        e["count"] += count
        if e["to"].islower() and not to.islower():
            e["to"] = to
        if source not in e["sources"]:
            e["sources"].append(source)

    seen, conflicts = set(), {}
    for c in approved_corrections(db, user_id):
        # Repeated submissions of the same review are a single decision.
        if c.suggestion_id is not None:
            if c.suggestion_id in seen:
                continue
            seen.add(c.suggestion_id)
        pairs = _word_pairs(c)
        for a, b in dict.fromkeys(pairs):
            conflicts.setdefault(a, set()).add(b.casefold())
            if not isolated or len(pairs) == 1:
                bucket(a, b, "correction")
    for e in db.query(models.LearningEvent).filter(
            models.LearningEvent.user_id == user_id, models.LearningEvent.kind == "correction").order_by(models.LearningEvent.id.desc()).limit(256).all():
        d = e.detail or {}
        frm, to = str(d.get("from") or ""), str(d.get("to") or "")
        if not valid(frm, to):
            continue
        # Pattern events only label; the Correction row already counted.
        bucket(frm, to, "pattern", count=0)
    rows = sorted(counts.values(), key=lambda r: (-r["count"], r["from"]))
    for r in rows:
        r["ambiguous"] = len(conflicts[r["from"]]) > 1
    return rows[:limit]


def reusable_patterns(db: Session, user_id: int) -> list[dict]:
    """Conflicting explicit corrections may prompt a question, never bias a draft."""
    return [p for p in recognition_patterns(db, user_id, limit=256, isolated=True)
            if p["count"] >= 2 and not p["ambiguous"]]


def matching_patterns(db: Session, user_id: int, original: str) -> list[dict]:
    from .reconstruction_service import _tokens
    tokens = set(_tokens(original))
    return [p for p in reusable_patterns(db, user_id) if p["from"] in tokens]


VOCAB_CONTEXT_LIMIT = 20
HISTORY_CONTEXT_LIMIT = 5
PATTERN_HINT_LIMIT = 5


def _lang_match(entry_lang: str, language: str) -> bool:
    mixed = {"en", "hi", "hinglish"}
    return entry_lang == language or ("hinglish" in (entry_lang, language) and entry_lang in mixed and language in mixed)


def personal_choices(db: Session, user_id: int, text: str, language: str) -> list[dict[str, str]]:
    """Local, user-selected drafts. Never send these choices to an ASR or LLM."""
    if not context_allowed(db, user_id):
        return []

    def key(value: str) -> str:
        return normalize_term(unicodedata.normalize("NFC", value)).removesuffix(".").removesuffix("।").strip()

    query = key(text)
    if not query or len(query) > 500:
        return []
    seen, choices = {query}, []

    def offer(value: str, source: str):
        if len(choices) >= 4 or not 0 < len(value) <= 1000:
            return
        normalized = key(value)
        if not normalized or normalized in seen:
            return
        seen.add(normalized)
        choices.append({"text": value, "source": source})

    # Explicit phrase expansions are shortcuts. A one-word substitution
    # still needs independent confirmations, even on an exact input match.
    stable = {(p["from"], p["to"].casefold()) for p in reusable_patterns(db, user_id)}
    for row in approved_corrections(db, user_id):
        if key(row.original_text) == query:
            pairs = _word_pairs(row)
            if len(pairs) == 1 and (pairs[0][0], pairs[0][1].casefold()) not in stable:
                continue
            offer(row.corrected_text, "correction")
    if len(choices) >= 4 or len(query) < 2 or query in STOP:
        return choices
    # Never infer a sentence from a fragment. Offer only explicit saved phrases
    # containing the entire input as a contiguous sequence of whole words.
    phrases = db.query(models.CommMemory).filter_by(
        user_id=user_id, kind="phrase", provenance="user-approved", source="user-approved"
    ).order_by(models.CommMemory.id.desc()).limit(256)
    candidates = [(e.term, e.language) for e in approved_vocab(db, user_id) if e.category == "phrase"]
    candidates.extend((e.content, e.language) for e in phrases)
    for value, lang in candidates:
        if (language == "auto" or _lang_match(lang, language)) and f" {query} " in f" {key(value)} ":
            offer(value, "phrase")
            if len(choices) == 4:
                break
    return choices


def retrieve_context(db: Session, user_id: int, transcript: str, language: str,
                     use_history: bool = True, *, secondary: str | None = None,
                     focused: bool = False) -> dict:
    """Bounded, approved-only contextual retrieval. These rules are uncalibrated.

    The candidate pool is capped at 256 rows per source. A relevant subset
    reaches reconstruction; original ASR evidence is never modified.
    """
    if not context_allowed(db, user_id):
        return {"vocab_map": {}, "spark_vocabulary": [], "history": [], "pattern_hints": [], "context_used": []}
    toks = {w.strip(".,!?।…“”\"()") for w in transcript.lower().split()}
    from .reconstruction_service import _tokens
    readings = [_tokens(s) for s in (transcript, secondary) if s]
    if focused:
        toks = {w for tokens in readings for w in tokens}
    vocab_map_full = vocab_map(db, user_id)
    entries = approved_vocab(db, user_id)
    patterns = [p for p in reusable_patterns(db, user_id) if p["from"] in toks
                and vocab_map_full.get(p["from"]) == p["to"]][:PATTERN_HINT_LIMIT]

    scored: dict[str, tuple[float, str, str]] = {}  # canonical -> (score, reason, kind)
    used: list[dict] = []
    for p in patterns:
        score = 100 + 10 * min(p["count"], 5)
        reason = f"you corrected '{p['from']}' → '{p['to']}' {p['count']}×"
        if p["to"] not in scored or scored[p["to"]][0] < score:
            scored[p["to"]] = (score, reason, "pattern")
    for e in entries:
        if focused:
            # Only whole terms present in one reading, never a longer private
            # phrase matched by a common word or across two recognition results.
            words = _tokens(e.term)
            if (not words or not set(words) - STOP or e.category == "phrase"
                    or not any(tokens[i:i + len(words)] == words for tokens in readings
                               for i in range(len(tokens)))):
                continue
        overlap = len((set(e.normalized.split()) | set(e.term.lower().split())) & toks)
        if not focused and not overlap and e.normalized not in transcript.lower():
            continue
        score = 50 + min(e.times_used, 10) + (20 if _lang_match(e.language, language) else 0)
        reason = f"your saved {e.category} ({e.language})"
        if e.status == "provisional":
            score -= 15
            reason += ", provisional — review suggested"
        if e.term not in scored or scored[e.term][0] < score:
            scored[e.term] = (score, reason, "vocabulary")
    ranked = sorted(scored.items(), key=lambda kv: -kv[1][0])[:8 if focused else VOCAB_CONTEXT_LIMIT]
    spark_vocabulary = bounded_terms([term for term, _ in ranked])
    for term, (score, reason, kind) in ranked:
        used.append({"kind": kind, "ref": term, "score": round(score, 1), "reason": reason})

    history: list[str] = []
    prefs = db.get(models.UserPreference, user_id)
    if not focused and use_history and (prefs is None or prefs.use_history):
        cands = db.query(models.ApprovedMessage).filter(
            models.ApprovedMessage.user_id == user_id).order_by(
            models.ApprovedMessage.id.desc()).limit(20).all()
        hscored = []
        for i, m in enumerate(cands):
            overlap = len(set(m.final_text.lower().split()) & toks)
            if not overlap:
                continue
            score = 10 * overlap + (20 if m.language == language else 0) + max(0, 10 - i)
            hscored.append((score, m.final_text))
        hscored.sort(key=lambda t: -t[0])
        history = [t[:500] for _, t in hscored[:HISTORY_CONTEXT_LIMIT]]
        for h in history:
            used.append({"kind": "history", "ref": h[:80], "score": None,
                         "reason": "your approved phrase resembles this transcript"})

    # Explicitly saved phrases are separate from communication history.
    phrases = [] if focused else db.query(models.CommMemory).filter(
        models.CommMemory.user_id == user_id, models.CommMemory.kind == "phrase",
        models.CommMemory.provenance == "user-approved", models.CommMemory.source == "user-approved"
    ).order_by(models.CommMemory.id.desc()).limit(256).all()
    phrases = sorted((m for m in phrases if _lang_match(m.language, language)
                      and set(m.content.lower().split()) & toks),
                     key=lambda m: (-len(set(m.content.lower().split()) & toks), -m.id))[:5]
    for phrase in phrases:
        if len(history) >= 5:
            break
        history.append(phrase.content[:500])
        used.append({"kind": "saved_phrase", "ref": phrase.id, "score": None,
                     "reason": "your approved phrase overlaps this transcript"})

    hints = [f"{p['from']}→{p['to']} ({p['count']}×)" for p in patterns]
    relevant_map = {k: v for k, v in vocab_map_full.items() if k in toks and v in spark_vocabulary}
    return {"vocab_map": relevant_map, "spark_vocabulary": spark_vocabulary,
            "history": history, "pattern_hints": hints, "context_used": used}


def applied_swaps(vocab: dict[str, str], original: str, suggested: str) -> list[dict]:
    """Which vocab swaps actually fired: variant was a token in the original,
    canonical is in the suggestion, variant is no longer a token there.

    Token-based on the variant side: substring matching blinds us exactly
    when it matters most ("arav" is a substring of "Aarav", so a substring
    check would claim the variant is still present after the swap fired).
    """
    o_toks = set(re.findall(r"[A-Za-z\u0900-\u097F']+", (original or "").lower()))
    s_toks = set(re.findall(r"[A-Za-z\u0900-\u097F']+", (suggested or "").lower()))
    s_raw = suggested or ""
    out = []
    for variant, canonical in vocab.items():
        if variant.lower() in o_toks and canonical in s_raw and variant.lower() not in s_toks:
            out.append({"variant": variant, "canonical": canonical})
    return out


def reverted_swap(swap: dict, final_text: str) -> bool:
    """Did the user undo this fired swap: variant token back, canonical gone."""
    f_toks = set(re.findall(r"[A-Za-z\u0900-\u097F']+", (final_text or "").lower()))
    return swap["variant"].lower() in f_toks and swap["canonical"] not in (final_text or "")


def review(db: Session, user_id: int) -> dict:
    """Phase 7: everything the system learned about one user, in one place.

    Vocabulary and memory entries carry the actions their endpoints
    support (edit/delete/rollback). Correction patterns are a derived,
    ranked view (count-descending, ambiguous flagged) — read-only here
    because no pattern is stored on its own; each pattern cites the
    Correction rows behind it. Suggestion stats show acceptance and
    false-personalization counts so claimed improvement stays checkable.
    """
    vocab = db.query(models.VocabularyEntry).filter(
        models.VocabularyEntry.user_id == user_id).order_by(
        models.VocabularyEntry.times_used.desc()).all()
    mem = db.query(models.CommMemory).filter(
        models.CommMemory.user_id == user_id).order_by(
        models.CommMemory.id.desc()).limit(100).all()
    patterns = recognition_patterns(db, user_id, limit=20)
    corrections = db.query(models.Correction).filter(
        models.Correction.user_id == user_id).all()
    corr_ids = {c.id for c in corrections}
    stats = dashboard(db, user_id)
    clips = db.query(models.CalibrationClip).filter(
        models.CalibrationClip.user_id == user_id).order_by(
        models.CalibrationClip.id.desc()).all()
    return {
        "vocabulary": [{"id": v.id, "term": v.term, "language": v.language,
                        "category": v.category, "status": v.status, "source": v.source,
                        "times_used": v.times_used, "times_corrected": v.times_corrected,
                        "actions": ["edit", "delete", "rollback"]} for v in vocab],
        "memory": [{"id": m.id, "kind": m.kind, "content": m.content,
                    "language": m.language, "version": m.version,
                    "actions": ["edit", "delete", "rollback"]} for m in mem],
        "correction_patterns": [{"rank": i + 1, "from": p["from"], "to": p["to"],
                                 "count": p["count"], "ambiguous": p["ambiguous"],
                                 "sources": p["sources"],
                                 "actions": [],
                                 "note": "derived from your saved corrections; "
                                         "nothing is stored or trained separately"}
                                for i, p in enumerate(patterns)],
        "profile_schema_version": 1,
        "profile_revision": hashlib.sha256(json.dumps({
            "vocab": [(v.id, v.version, v.status) for v in vocab],
            "memory": [(m.id, m.version) for m in mem],
            "corrections": [(c.id, c.corrected_text, c.provenance) for c in corrections],
            "preferences": {key: getattr(db.get(models.UserPreference, user_id), key, None)
                            for key in ("use_personalization", "learning_enabled", "cloud_personalization",
                                        "use_history", "preferred_language")},
        }, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
        "acoustic_model_trained": False,
        "correction_ids": sorted(corr_ids),
        "corrections": [{"id": c.id, "original_text": c.original_text,
                         "corrected_text": c.corrected_text, "provenance": c.provenance,
                         "actions": ["edit", "delete"]} for c in corrections],
        "suggestion_stats": {k: stats[k] for k in (
            "suggestions_total", "suggestions_accepted", "suggestions_rejected",
            "acceptance_rate", "false_personalizations", "unwanted_rate")},
        "calibration_clips": [{"id": c.id, "prompt_text": c.prompt_text,
                               "consent_granted": c.consent_granted,
                               "status": c.status} for c in clips],
        "calibration_note": "Consent-gated calibration storage only; "
                            "reference confirmation and training consent are separate. No acoustic model has been trained.",
    }


def recent_approved(db: Session, user_id: int, limit: int = 10) -> list[str]:
    prefs = db.get(models.UserPreference, user_id)
    if not context_allowed(db, user_id) or (prefs and not prefs.use_history):
        return []
    rows = (
        db.query(models.ApprovedMessage)
        .filter(models.ApprovedMessage.user_id == user_id)
        .order_by(models.ApprovedMessage.id.desc())
        .limit(limit)
        .all()
    )
    return [r.final_text for r in reversed(rows)]


def dashboard(db: Session, user_id: int) -> dict:
    vocab = db.query(models.VocabularyEntry).filter(models.VocabularyEntry.user_id == user_id).all()
    corrections = db.query(models.Correction).filter(models.Correction.user_id == user_id).all()
    suggestions = (
        db.query(models.Suggestion)
        .join(models.Transcript, models.Suggestion.transcript_id == models.Transcript.id)
        .join(models.AudioAsset, models.Transcript.audio_id == models.AudioAsset.id)
        .join(models.CommSession, models.AudioAsset.session_id == models.CommSession.id)
        .filter(models.CommSession.user_id == user_id)
        .all()
    )
    langs = Counter(a.language for a in db.query(models.ApprovedMessage).filter(models.ApprovedMessage.user_id == user_id).all())
    accepted = sum(1 for s in suggestions if s.status in ("accepted", "edited"))
    patterns = recognition_patterns(db, user_id, limit=5)
    all_patterns = recognition_patterns(db, user_id, limit=1000)
    saves = len(corrections)
    reused = sum(p["count"] for p in all_patterns if p["count"] >= 2)
    false_pers = db.query(models.LearningEvent).filter(
        models.LearningEvent.user_id == user_id,
        models.LearningEvent.kind == "false_personalization").count()
    return {
        "words_learned": len(vocab),
        "corrections_approved": len(corrections),
        "suggestions_accepted": accepted,
        "suggestions_rejected": sum(1 for s in suggestions if s.status == "rejected"),
        "suggestions_total": len(suggestions),
        "acceptance_rate": round(accepted / max(len(suggestions), 1), 3),
        "languages_used": dict(langs),
        "frequent_phrases": [{"phrase": text, "count": n} for text, n in Counter(c.corrected_text for c in corrections).most_common(5)],
        "top_vocabulary": [{"term": v.term, "times_used": v.times_used, "times_corrected": v.times_corrected} for v in sorted(vocab, key=lambda v: -v.times_used)[:10]],
        # Phase 5 profile section (additive — old keys untouched)
        "vocab_by_language": dict(Counter(v.language for v in vocab)),
        "provisional_count": sum(1 for v in vocab if v.status == "provisional"),
        "top_patterns": patterns,
        "ambiguous_terms": sorted({p["from"] for p in patterns if p["ambiguous"]}),
        # Phase 6 adaptation metrics (definitions in docs/phase-6-adaptation.md)
        "correction_saves": saves,
        "reused_corrections": reused,
        "reuse_rate": round(reused / max(saves, 1), 3),
        "false_personalizations": false_pers,
        "unwanted_rate": round(false_pers / max(len(suggestions), 1), 3),
    }
