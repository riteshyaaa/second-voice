"""Evidence-first reconstruction engine (the product's core guarantee).

Evidence hierarchy (never equally reliable):
  1. audio     — the original recording; primary evidence (replayable, stored
                 with consent). Only the user heard it directly.
  2. transcript— the ASR system's IMPERFECT INTERPRETATION of the audio
                 (verified live: Hindi पानी misheard as "Bani", छियालीस as
                 Korean). Never ground truth; suspicious readings stay suspect.
  3. personal  — user-approved vocabulary spellings
  4. contextual— conversation history / LLM fluency (weakest; never overrides)
  5. authority — the user's confirm/edit/reject (final, absolute)

Hard rules enforced on EVERY suggestion, including Meta Spark output:
- never drop/flip negation; never change numbers/quantities; never swap a
  name unless the approved vocabulary maps it; never turn uncertain speech
  into a definitive new claim; abstain when too uncertain.
"""
from collections import Counter
import difflib
import re
import unicodedata

from fastapi import HTTPException

from . import intent_models, muse_spark_service
from ..core.config import settings
from ..core.providers import ProviderStatus, meta_available

NEGATION = {"no", "not", "don't", "dont", "doesn't", "doesnt", "didn't", "didnt", "won't", "wont",
            "can't", "cant", "never", "n't", "nahi", "nahin", "nhi", "na", "mat", "nahī", "नहीं", "नही", "मत", "नको", "नाही"}
HEDGES = {"maybe", "perhaps", "possibly", "might", "could be", "not sure", "unclear"}
NUM_RE = re.compile(r"[+−-]?\d+(?:[.,:/-]\d+)*%?")
# Phase 7 semantic sets (deterministic, curated — not inferred).
MODALS = {"can", "could", "should", "would", "must", "might", "shall", "may",
          "सकता", "सकते", "सकती", "चाहिए", "पाहिजे"}
CONDITIONALS = {"if", "unless", "whether", "अगर", "यदि", "जर"}
DATE_RE = re.compile(r"\b\d{1,2}[:/.\-]\d{1,2}([:/.\-]\d{2,4})?\b|\b\d+\s?(am|pm)\b", re.I)
MONTHS = {"january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december",
          "जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त",
          "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"}
UNITS = {"mg", "ml", "kg", "km", "cm", "mm", "tablet", "tablets", "pill", "pills",
         "minute", "minutes", "hour", "hours", "day", "days", "week", "weeks",
         "गोली", "गोलियां", "बूंद", "किलो", "मिनट", "घंटे", "घंटा", "दिन", "रुपये", "पैसे"}
MEDICAL = {"doctor", "hospital", "emergency", "ambulance", "pain", "medicine", "pharmacy",
           "help", "allergy", "diabetes", "fever", "injury", "bleeding",
           "डॉक्टर", "अस्पताल", "मदद", "दर्द", "दवा", "दवाई", "बुखार", "चोट",
           "आपातकाल", "doctor", "dawai", "dard", "madad", "hospital"}

MEDICATION_CUES = {"medicine", "medication", "dose", "dosage", "tablet", "tablets",
                   "pill", "pills", "mg", "ml", "dawai", "goli", "दवा", "दवाई", "गोली"}

QUANTITIES = set("""
zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen
fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy
eighty ninety hundred thousand lakh crore million half quarter double twice dozen
शून्य एक दो तीन चार पाँच पांच छह छः सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह
सोलह सत्रह अठारह उन्नीस बीस तीस चालीस पचास साठ सत्तर अस्सी नब्बे सौ हजार हज़ार
लाख करोड़ आधा आधी डेढ़ ढाई साढ़े ek do teen chaar paanch das
""".split())

# Keep grammar edits small and reviewable.
_FIXES = [
    (re.compile(r"\bi want meet\b", re.I), "I want to meet"),
    (re.compile(r"\bi want go\b", re.I), "I want to go"),
]


def _spans(text: str):
    """Keep combining marks, joiners and internal apostrophes with the word."""
    start = None
    for i, char in enumerate(text):
        if (char.isalnum() or char in "_\u200c\u200d" or unicodedata.category(char).startswith("M")
                or (start is not None and char in "'’" and i + 1 < len(text) and text[i+1].isalnum())):
            if start is None:
                start = i
        elif start is not None:
            yield start, i
            start = None
    if start is not None:
        yield start, len(text)


def _tokens(text: str) -> list[str]:
    return [text[a:b].casefold().replace("’", "'") for a, b in _spans(text)]


def _spellings(vocab: dict[str, str]) -> dict[str, str]:
    aliases = {}
    for src, dst in vocab.items():
        if list(_spans(src)) != [(0, len(src))] or list(_spans(dst)) != [(0, len(dst))]:
            continue
        key = _tokens(src)[0]
        if aliases.setdefault(key, dst) != dst:
            aliases[key] = ""  # conflicting spellings
    return {k: v for k, v in aliases.items() if v and k != _tokens(v)[0]}


def _apply_spellings(text: str, vocab: dict[str, str]) -> tuple[str, list[dict]]:
    aliases = _spellings(vocab)
    changes, pieces = [], []
    offset = 0
    for a, b in _spans(text):
        word = text[a:b]
        replacement = aliases.get(_tokens(word)[0])
        if replacement:
            pieces.extend([text[offset:a], replacement])
            changes.append({"from": word, "to": replacement, "reason": "your approved spelling"})
            offset = b
    return "".join([*pieces, text[offset:]]), changes


def _negations(tokens: list[str]) -> list[str]:
    return [t for t in tokens if t in NEGATION or t.endswith("n't")]


def _negation_set(text: str) -> set[str]:
    """Phase 8 research uses presence, while reconstruction also compares counts."""
    return set(_negations(_tokens(text)))


def _numbers(text: str) -> list[str]:
    return ["".join(str(unicodedata.decimal(char, char)) for char in match)
            for match in NUM_RE.findall(text)]


def _word_set(text: str) -> set[str]:
    return set(re.findall(r"[A-Za-z']+|[\u0900-\u097F]+", (text or "").lower()))


def _proper_nouns(text: str) -> set[str]:
    """Latin-script capitalized words past sentence start (Devanagari has
    no case — uncovered there, documented). First token skipped: sentence
    position capitalizes ordinary words."""
    toks = re.findall(r"[A-Za-z']+", text or "")
    return {t for t in toks[1:] if t[:1].isupper()}


def _dates(text: str) -> list[str]:
    # finditer group(0): full matches — findall would return only the
    # captured subgroups ("10:30" vs "11:30" would both read ":30").
    found = sorted(m.group(0).lower() for m in DATE_RE.finditer(text or ""))
    months = sorted(_word_set(text) & MONTHS)
    return found + months


GUARD_CATEGORIES = ("negation", "number", "name", "datetime", "modal",
                      "conditional", "unit", "medical")

PRONOUNS = {"i", "you", "he", "she", "we", "they", "my", "your", "his", "her",
            "our", "their", "me", "him", "us", "them", "मैं", "मुझे", "तुम", "आप",
            "वह", "हम", "वे", "mera", "meri", "tum", "aap"}
DIRECTIONS = {"left", "right", "north", "south", "east", "west", "up", "down",
              "बाएं", "दाएं", "बायें", "दायें"}
INTENT = {"yes", "no", "agree", "refuse", "accept", "decline", "consent", "stop",
          "हाँ", "हां", "नहीं", "मत", "haan", "nahi", "nahin"}
_CONTENT_IGNORE = {"a", "an", "the", "is", "are", "am", "to", "of", "and", "please",
                   "i", "you", "he", "she", "we", "they", "my", "your", "me", "it"}


def _content_words(text: str) -> set[str]:
    return _word_set(text) - _CONTENT_IGNORE


def _guard_checks(original: str, proposed: str,
                  approved_swaps: dict[str, str] | None = None) -> list[tuple[str, str]]:
    """Single source of truth: (category, message) violations. Messages are
    stable API (explanations quote them); guard_scores() reads categories.

    approved_swaps ({variant-lower -> canonical}, user-approved vocabulary)
    exempts name pairs the user explicitly mapped: "dropped without
    approved mapping" does not fire when the mapping exists. Omitted (None)
    means no exemptions — the historical strict behavior.
    """
    found: list[tuple[str, str]] = []
    before, after = _tokens(original), _tokens(proposed)
    negatives = _negations(before)
    if negatives != _negations(after):
        found.append(("negation", "negation changed — intent would reverse"))
    if (_numbers(original) != _numbers(proposed)
            or [t for t in before if t in QUANTITIES] != [t for t in after if t in QUANTITIES]):
        found.append(("number", "number/quantity changed without evidence"))
    if ("?" in original) != ("?" in proposed):
        found.append(("question", "question/statement form changed; confirm intent"))
    if re.search(r"\bnot\b", original, re.I) and not re.search(r"\bnot\b|\bn't\b|never|no\b", proposed, re.I):
        if "negation changed" not in " ".join(m for _, m in found):
            found.append(("negation", "negation dropped"))
    # Phase 7 semantic preservation (deterministic layer)
    approved_swaps = _spellings(approved_swaps or {})
    o_names, p_names = _proper_nouns(original), _proper_nouns(proposed)
    p_lower = {p.lower() for p in p_names}
    dropped_names = o_names - p_names
    if approved_swaps:
        dropped_names = {n for n in dropped_names
                         if not (n.lower() in approved_swaps
                                 and str(approved_swaps[n.lower()]).lower() in p_lower)}
    if dropped_names:
        found.append(("name", f"name dropped without approved mapping: {sorted(dropped_names)[0]}"))
    added_names = {n for n in p_names if n.casefold() not in _word_set(original)}
    if approved_swaps:
        approved_targets = {str(v).lower() for k, v in approved_swaps.items()
                            if k in _word_set(original)}
        added_names = {n for n in added_names if n.lower() not in approved_targets}
    if added_names:
        found.append(("name", "name added without source evidence"))
    o_dates, p_dates = _dates(original), _dates(proposed)
    if o_dates != p_dates:
        found.append(("datetime", "date/time changed without evidence"))
    o_w, p_w = _word_set(original), _word_set(proposed)
    if (o_w & MODALS) != (p_w & MODALS):
        found.append(("modal", "modal verb changed — ability/permission intent at stake"))
    if bool(o_w & CONDITIONALS) != bool(p_w & CONDITIONALS):
        found.append(("conditional", "conditional changed — hypothetical turned definite or reverse"))
    o_units = sorted(w for w in o_w & UNITS)
    p_units = sorted(w for w in p_w & UNITS)
    if o_units != p_units:
        found.append(("unit", "quantity unit changed without evidence"))
    o_med = o_w & {m.lower() for m in MEDICAL}
    p_med = p_w & {m.lower() for m in MEDICAL}
    if o_med and not p_med:
        found.append(("medical", "medical/emergency term dropped — never remove calls for help"))
    elif o_med != p_med:
        found.append(("medical", "medical/emergency term changed; review the exact intended term"))
    if (o_w & PRONOUNS) != (p_w & PRONOUNS):
        found.append(("pronoun", "pronoun or relationship reference changed"))
    if (o_w & DIRECTIONS) != (p_w & DIRECTIONS):
        found.append(("direction", "direction changed"))
    if (o_w & INTENT) != (p_w & INTENT):
        found.append(("intent", "request, refusal or consent wording changed"))
    added = _content_words(proposed) - _content_words(original)
    missing = _content_words(original) - _content_words(proposed)
    # Sets alone lose repeated words and who did what to whom. Match aliases
    # at their original positions, never as a blanket target-name exemption.
    left = [t for t in before if t != "please"]
    right = [t for t in after if t != "please"]
    if left != right and Counter(left) == Counter(right):
        found.append(("content", "word order or roles changed; review the exact words"))
        if o_names and [t for t in left if t in p_lower] != [t for t in right if t in p_lower]:
            found.append(("name", "name order changed; check who is involved"))
    if len(left) == len(right):
        for i, (src, dst) in enumerate(zip(left, right)):
            if src in approved_swaps and _tokens(approved_swaps[src])[0] == dst:
                left[i] = dst
                missing.discard(src)
                added.discard(dst)
    if negatives and negatives == _negations(after) and left != right:
        found.append(("negation", "negation scope may have changed; check what was refused"))
    if (o_w | p_w) & MEDICATION_CUES and (
            added or missing or [t for t in before if not t.isdecimal()] !=
            [t for t in after if not t.isdecimal()]):
        found.append(("medical", "medication or dosage context changed; confirm the exact words"))
    changed_content = added | missing
    # Avoid repeating a pure negation difference as a generic content warning,
    # while still exposing an independent insertion in the same proposal.
    only_negation = changed_content and changed_content <= NEGATION | {"do", "does", "did"}
    if changed_content and not only_negation:
        found.append(("content", "content word added, omitted or substituted; confirm against source"))
    if not found and left != right:
        # Allow narrow grammar additions while preserving sequence and count.
        def normalized(words):
            return [w for w in words if w not in {"a", "an", "the", "to", "am", "is", "are"}]
        if normalized(left) != normalized(right):
            found.append(("content", "word order or repetition changed; check the draft"))
    return found


def violates_guards(original: str, proposed: str,
                    approved_swaps: dict[str, str] | None = None) -> list[str]:
    """Return list of violated meaning-preservation rules (empty = safe)."""
    return [m for _, m in _guard_checks(original, proposed, approved_swaps)]


def guard_scores(original: str, proposed: str,
                 approved_swaps: dict[str, str] | None = None) -> dict[str, bool]:
    """Phase 11: per-category preservation (True = preserved)."""
    failed = {c for c, _ in _guard_checks(original, proposed, approved_swaps)}
    return {c: (c not in failed) for c in GUARD_CATEGORIES}


def risk_floor(original: str) -> str:
    """Minimum meaning risk from the original alone: medical/emergency
    content always deserves care, even when the transcript looks clean."""
    if _word_set(original) & (MEDICAL | MEDICATION_CUES):
        return "medium"
    return "low"


def escalate(out: dict, indicators: list[dict]) -> dict:
    """Uncertainty-gated risk: risk-severity observables lift an
    under-confident 'low', and meaning divergence forces clarification.
    Never lowers anything — abstentions pass through untouched."""
    if out.get("abstained"):
        return out
    sevs = {i.get("severity") for i in indicators or []}
    kinds = {i.get("kind") for i in indicators or []}
    out = dict(out)
    if "risk" in sevs and out.get("meaning_risk") == "low":
        out["meaning_risk"] = "medium"
        out["explanation"] = (out.get("explanation", "") + " Risk raised: recording or recognition evidence is weak.").strip()
    if "meaning_divergence" in kinds and not out.get("needs_clarification"):
        out["needs_clarification"] = True
        out["clarification_question"] = out.get("clarification_question") or "Two readings differ in meaning — which did you intend?"
        if out.get("meaning_risk") == "low":
            out["meaning_risk"] = "medium"
    floor = risk_floor(out.get("original_text", ""))
    order = {"low": 0, "medium": 1, "high": 2}
    if order.get(floor, 0) > order.get(out.get("meaning_risk", "low"), 0):
        out["meaning_risk"] = floor
    return out


def rules_only_suggestion(original: str, vocab_map: dict[str, str]) -> dict:
    """Deterministic, meaning-safe suggestion. Always available offline."""
    text = " ".join(original.split())
    if not text:
        return _out(original, "", "Empty transcript — nothing to reconstruct.", [], [], True, "What would you like to say?", True, "high")
    proposed, changed = _apply_spellings(text, vocab_map)
    # 2. minimal safe grammar fixes
    for pat, rep in _FIXES:
        if match := pat.search(proposed):
            proposed = pat.sub(rep, proposed)
            changed.append({"from": match.group(),
                            "to": rep, "reason": "suggested grammar edit"})
    if not proposed.endswith((".", "?", "!", "।")):
        proposed += "."
    problems = violates_guards(text, proposed, vocab_map)
    if problems:
        return _out(original, original, "Kept your exact words — auto-fix would risk changing meaning: " + "; ".join(problems),
                    [], [original], True, "Did you mean this exactly as written?", True, "high")
    if len(text.split()) <= 2:
        return _out(original, proposed, "Very short input — check the draft and add words if needed.",
                    changed, [proposed], True, "Could you add a word about what you need?", False, "medium")
    explanation = "Review the suggested edits before confirming." if proposed != original else "No changes suggested."
    return _out(original, proposed, explanation, changed, [], False, "", False, "low")


def _out(original, proposed, explanation, changed, alternatives, needs_q, question, abstained, risk,
         evidence_for=None, evidence_missing=None, uncertainty_reasons=None) -> dict:
    return {
        "original_text": original, "proposed_text": proposed, "explanation": explanation,
        "changed_words": changed, "alternatives": alternatives,
        "needs_clarification": needs_q, "clarification_question": question,
        "abstained": abstained, "meaning_risk": risk,
        "evidence_for": evidence_for or [],  # Phase 7: what supports each change
        "evidence_missing": evidence_missing or [],  # Phase 7: what could not be verified
        "uncertainty_reasons": uncertainty_reasons or [],  # Phase 7: echoed observables
    }


def diff_words(original: str, proposed: str) -> list[dict]:
    sm = difflib.SequenceMatcher(None, original.split(), proposed.split())
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            out.append({"from": " ".join(original.split()[i1:i2]), "to": " ".join(proposed.split()[j1:j2]), "reason": tag})
    return out


async def suggest(transcript: str, vocab_map: dict[str, str], history: list[str],
                  language: str, user_request: str, reliability: str = "",
                  context: dict | None = None, *, local_only: bool = False,
                  reasoning_provider: str | None = None) -> tuple[dict, ProviderStatus]:
    """Apply the same meaning checks to every explicit text provider.

    Phase 6: when retrieval `context` is provided, Spark gets the scored
    subset (spark_vocabulary/history/pattern_hints) instead of the full
    dumps — deterministic rules still see the full approved map.
    """
    base = rules_only_suggestion(transcript, vocab_map)
    spark_vocab = (context or {}).get("spark_vocabulary", list(vocab_map.values()))
    spark_hist = (context or {}).get("history", history)
    hints = (context or {}).get("pattern_hints", [])
    used = (context or {}).get("context_used", [])
    indicators = (context or {}).get("uncertainty", [])
    secondary_text = (context or {}).get("secondary_text")
    spans = (context or {}).get("language_spans", [])
    if reasoning_provider not in (None, "local-rules", "meta", "openai", "anthropic"):
        raise HTTPException(422, "Unsupported text provider")
    local_only = local_only or reasoning_provider == "local-rules"
    if local_only or (reasoning_provider is None and not meta_available(settings.META_API_KEY)):
        out = dict(base)
        provider = "local-rules" if local_only else "dev-fallback"
        out.update(provider=provider, model_version="rules-v1.3")
        if used:
            out["context_used"] = used
        out["candidates"] = label_candidates(transcript, vocab_map, out, secondary_text)
        out = escalate(out, indicators)
        detail = "Local rules requested" if local_only else "META_API_KEY not set; deterministic rules only"
        return out, ProviderStatus(provider, out["model_version"], False, detail)
    reliability = reliability or "Transcript is an unverified ASR interpretation (no confidence scores); audio is primary."
    if reasoning_provider == "meta" and not meta_available(settings.META_API_KEY):
        raise HTTPException(503, {"code": "TEXT_MODEL_UNAVAILABLE",
                                  "message": "Selected text model is unavailable."})
    try:
        if reasoning_provider in ("openai", "anthropic"):
            spark, status = await intent_models.reconstruct(
                reasoning_provider, transcript, language, user_request, context or {})
        else:
            spark, status = await muse_spark_service.reconstruct(
                transcript, f"ASR interpretation (imperfect): {transcript!r}", spark_vocab, spark_hist,
                language, user_request, reliability, pattern_hints=hints,
                secondary_transcript=secondary_text, uncertainty_indicators=indicators,
                language_spans=spans)
        if reasoning_provider and not spark.proposed_text.strip():
            raise ValueError("Missing proposal")
    except HTTPException:
        raise
    except Exception:  # transport or malformed → labelled rules fallback
        if reasoning_provider:
            raise HTTPException(502, {"code": "TEXT_MODEL_FAILED",
                "message": "Selected model could not produce a valid draft. Try local review."}) from None
        out = dict(base)
        out.update(provider="dev-fallback", model_version="rules-v1.3")
        out["explanation"] += " AI unavailable; showing the labelled rules-only suggestion."
        out["candidates"] = label_candidates(transcript, vocab_map, out, secondary_text)
        return escalate(out, indicators), ProviderStatus("dev-fallback", out["model_version"], False, "Provider unavailable")
    problems = violates_guards(transcript, spark.proposed_text or transcript, vocab_map)
    if problems or not (spark.proposed_text or "").strip():
        from ..core.telemetry import observe
        observe("reconstruct", "rejected", event=True)
        # REJECT the model output — return abstention, keep transcript.
        out = _out(transcript, transcript,
                   "The AI suggestion was rejected because it could change your meaning: " + "; ".join(problems or ["empty output"]),
                   [], [transcript], True, "Which words should be changed?",
                   True, "high")
        out.update(provider=status.name, model_version=status.model_version)
        out["candidates"] = label_candidates(transcript, vocab_map, base, secondary_text)
        out["candidates"].append({"source": "contextual", "kind": "rejected", "usable": False,
                                  "guards": problems, "explanation": "Draft withheld to preserve meaning."})
        return out, status
    merged_changed = diff_words(transcript, spark.proposed_text.strip())
    alts = []
    seen = {_reading_key(transcript), _reading_key(spark.proposed_text)}
    for alternative in spark.alternatives + [base["proposed_text"]]:
        text = " ".join(alternative.split())
        if not text or len(text) > 1000 or _reading_key(text) in seen:
            continue
        if violates_guards(transcript, text, vocab_map):
            continue
        alts.append(text)
        seen.add(_reading_key(text))
        if len(alts) == 3:
            break
    out = _out(transcript, spark.proposed_text.strip(), spark.explanation or base["explanation"],
               merged_changed or diff_words(transcript, spark.proposed_text.strip()),
               alts, spark.needs_clarification, spark.clarification_question, False, spark.meaning_risk,
               evidence_for=[], evidence_missing=["The text model did not hear the audio."],
               uncertainty_reasons=[u["kind"] for u in indicators if "kind" in u])
    out.update(provider=status.name, model_version=status.model_version)
    out["candidates"] = label_candidates(transcript, vocab_map, base, secondary_text,
                                         spark.proposed_text)
    existing = {_reading_key(c["text"]) for c in out["candidates"] if c.get("text")}
    for text in alts:
        if _reading_key(text) not in existing:
            out["candidates"].append({"source": "contextual", "kind": "text", "text": text,
                "explanation": "Another possible wording. Check it against your original.",
                "guards": [], "usable": True})
    if used:
        out["context_used"] = used
    return escalate(out, indicators), status


def _reading_key(text: str) -> tuple[str, ...]:
    """Ignore punctuation and polite filler when ranking distinct readings."""
    return tuple(word for word in _tokens(text) if word != "please")


def label_candidates(transcript: str, vocab_map: dict[str, str], base_out: dict,
                     secondary_text: str | None = None,
                     spark_text: str | None = None) -> list[dict]:
    """Source-labelled candidates for one transcript. Pure.

    Sources: rules (deterministic layer), vocab (approved spellings only),
    alternative-asr (second engine reading), contextual (Spark proposal),
    acoustic (regions where engines disagree — flags, not proposals).
    Every text candidate carries its guard verdict; `usable` is False when
    guards fire, and the candidate is kept (labelled) rather than hidden.
    """
    t = " ".join((transcript or "").split())
    cands: list[dict] = []

    def _text(source: str, text: str, explanation: str) -> dict | None:
        text = " ".join(text.split())
        if not text or text == t:
            return None
        guards = violates_guards(t, text, vocab_map)
        cand = {"source": source, "kind": "text", "text": text,
                "explanation": explanation, "guards": guards,
                "usable": not guards}
        cands.append(cand)
        return cand

    base = base_out or {}
    if base.get("proposed_text"):
        made = _text("rules", base["proposed_text"],
                     base.get("explanation", "Deterministic rules layer."))
        if made is not None:
            made["usable"] = made["usable"] and not base.get("abstained", False)

    vocab_only, _ = _apply_spellings(t, vocab_map or {})
    if vocab_only != t:
        _text("vocab", vocab_only, "Your approved spellings applied, nothing else changed.")

    sec = " ".join((secondary_text or "").split())
    if sec and sec != t:
        _text("alternative-asr", sec,
              "What the second engine heard. Kept verbatim; usability is guard-checked.")

    spk = " ".join((spark_text or "").split())
    if spk and spk != t:
        _text("contextual", spk, "Context-aware proposal. Kept verbatim; usability is guard-checked.")

    if sec and sec != t:
        for chunk in diff_words(t, sec):
            if chunk.get("from"):
                cands.append({"source": "acoustic", "kind": "uncertain-span",
                              "span": chunk["from"], "reason": chunk.get("reason", "replace"),
                              "explanation": "The engines heard this region differently — "
                                             "the acoustics here are uncertain.",
                              "guards": [], "usable": True})
    return cands


def spelling_choice(text: str, source: str, target: str) -> str | None:
    """One nearby spelling, once. No inferred completion or cascading edits."""
    from difflib import SequenceMatcher
    if SequenceMatcher(None, source, target.lower()).ratio() < 0.8:
        return None
    mapping = {source: target}
    proposal, changes = _apply_spellings(text, mapping)
    if len(changes) != 1 or violates_guards(text, proposal, mapping):
        return None
    return proposal


def alternatives(transcript: str, vocab_map: dict[str, str], count: int = 3) -> list[str]:
    base = rules_only_suggestion(transcript, vocab_map)["proposed_text"]
    cands = [base, transcript.strip()]
    seen, out = set(), []
    for c in cands:
        if c and c not in seen and not violates_guards(transcript, c, vocab_map):
            seen.add(c)
            out.append(c)
    return out[:count]
