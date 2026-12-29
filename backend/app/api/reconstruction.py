import asyncio

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .. import models, schemas
from ..core.database import get_db
from ..core.config import settings
from ..core.deps import current_user, expensive_operation
from ..services import clarification_service, language_service, muse_wonder_service, personalization_service, reconstruction_service, uncertainty_service

router = APIRouter(prefix="/api/v1", tags=["reconstruction"])
_active_reconstructions: dict[tuple[int, int], asyncio.Task] = {}


def _questions_for(db: Session, user_id: int, s: models.Suggestion) -> list[dict]:
    t = s.transcript
    ev = t.evidence or {}
    providers = ev.get("providers", []) or []
    return clarification_service.build_questions(
        t.text_original, ev,
        {"alternatives": s.alternatives, "needs_clarification": s.needs_clarification,
         "clarification_question": s.clarification_question},
        personalization_service.recognition_patterns(db, user_id, limit=50),
        t.provider, providers[1].get("name") if len(providers) > 1 else None)


def _owned_transcript(db: Session, user_id: int, transcript_id: int) -> models.Transcript:
    t = (
        db.query(models.Transcript)
        .join(models.AudioAsset, models.Transcript.audio_id == models.AudioAsset.id)
        .join(models.CommSession, models.AudioAsset.session_id == models.CommSession.id)
        .filter(models.Transcript.id == transcript_id, models.CommSession.user_id == user_id)
        .first()
    )
    if t is None:
        raise HTTPException(status_code=404, detail="Transcript not found")
    return t


@router.post("/reconstruction")
async def reconstruct(body: schemas.ReconstructIn, request: Request,
                      user: models.User = Depends(expensive_operation), db: Session = Depends(get_db)):
    t = _owned_transcript(db, user.id, body.transcript_id)
    provider = body.reasoning_provider
    if body.local_only and provider not in (None, "local-rules"):
        raise HTTPException(422, "Local review cannot use a cloud model.")
    cloud = (provider != "local-rules" if provider else bool(settings.META_API_KEY) and not body.local_only)
    if cloud and not body.allow_external_processing:
        raise HTTPException(status_code=403, detail={"code": "EXTERNAL_PROCESSING_CONSENT_REQUIRED",
            "message": "Cloud reconstruction requires separate permission for this request."})
    secondary = (t.evidence or {}).get("secondary_text")
    focused = cloud and provider in (None, "meta")
    if personalization_service.context_allowed(db, user.id, cloud):
        ctx = personalization_service.retrieve_context(
            db, user.id, t.text_original, t.language,
            use_history=not focused, secondary=secondary, focused=focused)
    else:
        ctx = {"vocab_map": {}, "spark_vocabulary": [], "history": [], "pattern_hints": [], "context_used": []}
    ctx["uncertainty"] = (t.evidence or {}).get("uncertainty", [])
    ctx["secondary_text"] = secondary
    ctx["language_spans"] = language_service.detect_language(t.text_original).get("spans", [])
    vocab, history = ctx["vocab_map"], ctx["history"]
    # Evidence hierarchy: the AUDIO is primary; this transcript is the ASR
    # system's interpretation of it. Phase 3: the reliability note is built
    # from the stored evidence package (observables only), not hand-written.
    ev = t.evidence or {}
    indicators = ev.get("uncertainty")
    if indicators is None:  # pre-Phase-3 rows: derive from what's stored
        indicators = uncertainty_service.summarize(
            {"text": t.text_original, "language": t.language, "provider": t.provider},
            {"verdict": "single"}, None)
    reliability = uncertainty_service.reliability_text(t.provider, t.model_version, t.language, indicators, t.confidence)
    transcript_id, original_text, language = t.id, t.text_original, t.language
    # The row is a durable ordering token. Pending work is never confirmable.
    db.query(models.Transcript.id).filter_by(id=transcript_id).with_for_update().one()
    row = models.Suggestion(transcript_id=transcript_id, proposed_text="", status="processing")
    db.add(row)
    db.commit()
    request_row_id = row.id
    key = (user.id, transcript_id)
    db.rollback()

    async def disconnected() -> None:
        while True:
            if await request.is_disconnected():
                return
            await asyncio.sleep(0.1)

    provider = asyncio.create_task(reconstruction_service.suggest(
        original_text, vocab, history, language, body.user_request, reliability, context=ctx,
        local_only=body.local_only or provider == "local-rules",
        **({"reasoning_provider": provider} if provider else {})))
    older = _active_reconstructions.get(key)
    if older is not None and not older.done():
        older.cancel()  # includes work queued on the provider semaphore
    _active_reconstructions[key] = provider
    watcher = asyncio.create_task(disconnected())
    try:
        done, _ = await asyncio.wait({provider, watcher}, return_when=asyncio.FIRST_COMPLETED)
        if watcher in done:
            provider.cancel()
            await asyncio.gather(provider, return_exceptions=True)
            row.status = "cancelled"
            db.commit()
            raise HTTPException(status_code=499, detail={"code": "CLIENT_DISCONNECTED"})
        if provider.cancelled():
            row.status = "superseded"
            db.commit()
            raise HTTPException(status_code=409, detail={"code": "STALE_RECONSTRUCTION"})
        out, status = provider.result()
        if status.name == "dev-fallback":
            from ..core.telemetry import observe
            observe("reconstruct", "fallback", event=True)
    except asyncio.CancelledError:
        provider.cancel()
        await asyncio.gather(provider, return_exceptions=True)
        row.status = "cancelled"
        db.commit()
        raise
    except Exception:
        if row.status == "processing":
            row.status = "failed"
            db.commit()
        raise
    finally:
        watcher.cancel()
        if _active_reconstructions.get(key) is provider:
            _active_reconstructions.pop(key, None)

    db.query(models.Transcript.id).filter_by(id=transcript_id).with_for_update().one()
    db.refresh(row)
    newest_id = (db.query(models.Suggestion.id)
                 .filter(models.Suggestion.transcript_id == transcript_id)
                 .order_by(models.Suggestion.id.desc()).limit(1).scalar())
    if newest_id != request_row_id or row.status != "processing":
        if row.status == "processing":
            row.status = "superseded"
            db.commit()
        raise HTTPException(status_code=409, detail={"code": "STALE_RECONSTRUCTION",
            "message": "A newer reconstruction or cancellation replaced this request."})
    # An opt-out or deletion may have landed during the provider call. Never
    # publish a response based on context the speaker has just withdrawn.
    if ctx["spark_vocabulary"] or ctx["pattern_hints"] or ctx["history"]:
        current = personalization_service.retrieve_context(
            db, user.id, original_text, language, use_history=not focused,
            secondary=secondary, focused=focused)
        if (not personalization_service.context_allowed(db, user.id, cloud)
                or any(current[k] != ctx[k] for k in ("spark_vocabulary", "pattern_hints", "history"))):
            row.status = "superseded"
            db.commit()
            raise HTTPException(409, {"code": "STALE_RECONSTRUCTION",
                                      "message": "Saved words changed. Request a new suggestion."})
    row.proposed_text = out["proposed_text"]
    row.explanation = out["explanation"]
    row.changed_words = out["changed_words"]
    row.alternatives = out["alternatives"]
    row.needs_clarification = out["needs_clarification"]
    row.clarification_question = out["clarification_question"]
    row.abstained = out["abstained"]
    row.evidence_for = out.get("evidence_for", [])
    row.evidence_missing = out.get("evidence_missing", [])
    row.candidates = out.get("candidates", [])
    row.provider = out.get("provider", status.name)
    row.model_version = out.get("model_version", status.model_version)
    row.status = "pending"
    db.commit()
    db.refresh(row)
    review = _review(db, user.id, row)
    return {"suggestion_id": row.id, **out, "provider": row.provider, "model_version": row.model_version,
            "routed_to_wonder": False, "review": review, "needs_clarification": bool(review["questions"])}


@router.post("/reconstruction/alternatives")
def alternatives(body: schemas.AlternativesIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    t = _owned_transcript(db, user.id, body.transcript_id)
    vocab = personalization_service.vocab_map(db, user.id)
    return {"alternatives": reconstruction_service.alternatives(t.text_original, vocab, body.count)}


@router.get("/reconstruction/questions/{suggestion_id}")
def clarify_questions(suggestion_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Phase 8: targeted clarification questions for one suggestion.

    Built deterministically from stored evidence — engine disagreements,
    ambiguous personal patterns, language mismatch. Includes the audio
    replay URL (full clip; segment timings don't exist) and the current
    answers so clients can render state.
    """
    s = (
        db.query(models.Suggestion)
        .join(models.Transcript, models.Suggestion.transcript_id == models.Transcript.id)
        .join(models.AudioAsset, models.Transcript.audio_id == models.AudioAsset.id)
        .join(models.CommSession, models.AudioAsset.session_id == models.CommSession.id)
        .filter(models.Suggestion.id == suggestion_id, models.CommSession.user_id == user.id)
        .first()
    )
    if s is None:
        raise HTTPException(status_code=404, detail="Suggestion not found")
    return _review(db, user.id, s)


def _review(db: Session, user_id: int, s: models.Suggestion) -> dict:
    t = s.transcript
    questions = _questions_for(db, user_id, s)
    answers = clarification_service.current_answers(questions, s.clarification_answers)
    choices = personalization_service.personal_choices(db, user_id, t.text_original, t.language)
    patterns = personalization_service.matching_patterns(db, user_id, t.text_original)
    swaps = personalization_service.applied_swaps(
        {p["from"]: p["to"] for p in patterns}, t.text_original, s.proposed_text)
    matches = [p for p in patterns if any(x["variant"] == p["from"] for x in swaps)]
    audio_url = None
    if t.audio.consent_stored:
        from ..services import audio_service
        prefs = db.get(models.UserPreference, user_id)
        try:
            audio_service.assert_retained(t.audio.file_path,
                prefs.audio_retention_days if prefs else settings.AUDIO_RETENTION_DAYS, t.audio.created_at)
        except (HTTPException, OSError):
            pass  # Expired or unavailable audio must not prevent text review.
        else:
            audio_url = f"/api/v1/audio/sessions/{t.audio.session_id}/audio/{t.audio_id}"
    return {"suggestion_id": s.id, "audio_url": audio_url, "questions": questions,
            "answers": answers, "personal_choices": choices, "matching_corrections": matches,
            "review_revision": clarification_service.fingerprint([s.id, questions, answers, choices, matches]),
            "unresolved_blockers": [q["id"] for q in clarification_service.unresolved_blockers(questions, answers)]}


def _verify_revision(review: dict, expected: str | None):
    if expected is not None and review["review_revision"] != expected:
        raise HTTPException(409, {"code": "STALE_REVIEW", "message": "Review the current questions and choices."})


@router.post("/reconstruction/questions/{suggestion_id}/answer")
def answer_question(suggestion_id: int, body: schemas.ClarifyAnswerIn,
                    user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Phase 8: answer or explicitly skip one question."""
    from .feedback import _owned_suggestion, _require_current
    s = _owned_suggestion(db, user.id, suggestion_id)
    review = _review(db, user.id, s)
    _verify_revision(review, body.review_revision)
    questions = review["questions"]
    q = next((x for x in questions if x["id"] == body.question_id), None)
    if q is None:
        raise HTTPException(status_code=404, detail="Question not found (it may have resolved)")
    try:
        record = clarification_service.apply_answer(q, body.kind, body.value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid clarification answer.") from exc
    _require_current(db, s)
    draft = body.draft if body.draft is not None else s.transcript.text_original
    preview = clarification_service.preview(q, record, draft)
    record["question_key"] = clarification_service.fingerprint(q)
    answers = {**review["answers"], q["id"]: record}
    s.clarification_answers = answers
    review["answers"] = answers
    review["review_revision"] = clarification_service.fingerprint(
        [s.id, questions, answers, review["personal_choices"], review["matching_corrections"]])
    review["unresolved_blockers"] = [x["id"] for x in clarification_service.unresolved_blockers(questions, answers)]
    db.commit()
    return {**review, "question_id": q["id"], "recorded": record, **preview}


@router.post("/reconstruction/clarify/{suggestion_id}")
async def clarify(suggestion_id: int, allow_external_processing: bool = False,
                  user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    s = (
        db.query(models.Suggestion)
        .join(models.Transcript, models.Suggestion.transcript_id == models.Transcript.id)
        .join(models.AudioAsset, models.Transcript.audio_id == models.AudioAsset.id)
        .join(models.CommSession, models.AudioAsset.session_id == models.CommSession.id)
        .filter(models.Suggestion.id == suggestion_id, models.CommSession.user_id == user.id)
        .first()
    )
    if s is None:
        raise HTTPException(status_code=404, detail="Suggestion not found")
    if settings.META_API_KEY and not allow_external_processing:
        raise HTTPException(status_code=403, detail={"code": "EXTERNAL_PROCESSING_CONSENT_REQUIRED",
            "message": "Cloud clarification requires separate permission for this request."})
    private_context_allowed = personalization_service.context_allowed(db, user.id, bool(settings.META_API_KEY))
    history = personalization_service.recent_approved(db, user.id) if private_context_allowed else []
    candidates = [s.proposed_text] + (s.alternatives or [])
    if settings.META_API_KEY and not private_context_allowed:
        # The saved suggestion may contain a name introduced by local
        # personalization earlier, even if context use was disabled later.
        # Rebuild from the original ASR text before any cloud call.
        candidates = [reconstruction_service.rules_only_suggestion(s.transcript.text_original, {})["proposed_text"]]
    try:
        raw, status = await muse_wonder_service.resolve(
            s.transcript.text_original, candidates, history)
    except RuntimeError as exc:
        # Labelled: Wonder unavailable → return the stored clarification question.
        return {"provider": "dev-fallback", "ranked": [], "contradiction": "",
                "clarification_question": s.clarification_question or "Could you say the key word once more?",
                "note": "Muse Wonder is unavailable."}
    return {"provider": status.name, **raw}
