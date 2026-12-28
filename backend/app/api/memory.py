from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..core.database import get_db
from ..core.deps import current_user
from ..services import personalization_service
from ..services.personalization_service import normalize_term

router = APIRouter(prefix="/api/v1", tags=["vocabulary-memory"])


# --- Vocabulary ---
def _owned_vocabulary(db: Session, user_id: int, entry_id: int) -> models.VocabularyEntry:
    entry = db.query(models.VocabularyEntry).filter_by(
        id=entry_id, user_id=user_id).with_for_update().first()
    if entry is None:
        raise HTTPException(404, "Entry not found")
    return entry


def _sync_vocabulary_events(db: Session, entry: models.VocabularyEntry, previous: str, *, forget=False):
    # Before entry_id was recorded the event held the spelling at creation.
    # The oldest pre-edit snapshot retains it even across multiple rollbacks.
    initial = db.query(models.ProfileRevision.snapshot).filter_by(
        user_id=entry.user_id, entity="vocab", entity_id=entry.id
    ).order_by(models.ProfileRevision.id).limit(1).scalar()
    original = normalize_term((initial or {}).get("term") or previous)
    events = db.query(models.LearningEvent).filter_by(user_id=entry.user_id, kind="vocab")
    linked, legacy, owned = set(), [], []
    for event in events.order_by(models.LearningEvent.id).with_for_update().yield_per(100):
        detail = event.detail or {}
        if "entry_id" in detail:
            linked.add(detail["entry_id"])
            if detail["entry_id"] == entry.id:
                owned.append(event)
        elif normalize_term(str(detail.get("term", ""))) == original:
            legacy.append(event)

    if legacy and not owned:
        # A rename frees the spelling for reuse. Pair unlinked creations by
        # insertion order, excluding entries with a known event. SQLite's
        # timestamps alone cannot distinguish creations within one second.
        vocab, revision = models.VocabularyEntry, models.ProfileRevision
        first = (db.query(revision.snapshot).filter(
            revision.user_id == entry.user_id, revision.entity == "vocab",
            revision.entity_id == vocab.id
        ).order_by(revision.id).limit(1).correlate(vocab).scalar_subquery())
        rows = (db.query(vocab.id, vocab.term, first).filter_by(user_id=entry.user_id)
                .order_by(vocab.id).yield_per(100))
        matches = (vid for vid, term, snapshot in rows if vid not in linked
                   and normalize_term((snapshot or {}).get("term") or term) == original)
        for vid, event in zip(matches, legacy):
            if vid == entry.id:
                owned.append(event)
                break
    for event in owned:
        if forget:
            db.delete(event)
        else:
            event.detail = {"entry_id": entry.id, "term": entry.term, "language": entry.language}


@router.get("/vocabulary")
def list_vocab(user: models.User = Depends(current_user), db: Session = Depends(get_db),
               language: str | None = None):
    q = db.query(models.VocabularyEntry).filter(models.VocabularyEntry.user_id == user.id)
    if language:
        q = q.filter(models.VocabularyEntry.language == language)
    rows = q.order_by(models.VocabularyEntry.term).all()
    return [{"id": r.id, "term": r.term, "language": r.language, "category": r.category,
             "source": r.source, "status": r.status, "version": r.version,
             "times_used": r.times_used, "times_corrected": r.times_corrected} for r in rows]


@router.post("/vocabulary")
def add_vocab(body: schemas.VocabIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    entry = personalization_service.upsert_vocab(db, user.id, body.term, body.language, body.category)
    db.commit()
    return {"id": entry.id, "term": entry.term}


@router.patch("/vocabulary/{entry_id}")
def edit_vocab(entry_id: int, body: schemas.VocabPatch, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Phase 5: every learned entry is editable (edits bump version)."""
    r = _owned_vocabulary(db, user.id, entry_id)
    previous = r.term
    if body.term is not None:
        norm = normalize_term(body.term)
        if not norm:
            raise HTTPException(422, "Vocabulary must not be blank")
        if db.query(models.VocabularyEntry).filter(
            models.VocabularyEntry.user_id == user.id, models.VocabularyEntry.normalized == norm,
            models.VocabularyEntry.id != r.id).first():
            raise HTTPException(409, "That vocabulary entry already exists")
    db.add(models.ProfileRevision(user_id=user.id, entity="vocab", entity_id=r.id,
                                  snapshot={"term": r.term, "language": r.language,
                                            "category": r.category, "status": r.status,
                                            "version": r.version}))
    if body.term is not None:
        r.term = body.term.strip()
        r.normalized = normalize_term(body.term)
    if body.language is not None:
        r.language = body.language
    if body.category is not None:
        r.category = body.category
    if body.status is not None:
        if body.status not in ("approved", "provisional"):
            raise HTTPException(status_code=422, detail="status must be approved|provisional")
        r.status = body.status
    r.version += 1
    _sync_vocabulary_events(db, r, previous)
    db.commit()
    return {"id": r.id, "term": r.term, "version": r.version, "status": r.status}


@router.get("/vocabulary/{entry_id}/revisions")
def vocab_revisions(entry_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Phase 6: pre-edit snapshots for rollback review."""
    rows = db.query(models.ProfileRevision).filter(
        models.ProfileRevision.user_id == user.id, models.ProfileRevision.entity == "vocab",
        models.ProfileRevision.entity_id == entry_id).order_by(models.ProfileRevision.id.desc()).all()
    return [{"id": x.id, "snapshot": x.snapshot, "created_at": x.created_at} for x in rows]


@router.post("/vocabulary/{entry_id}/rollback/{rev_id}")
def vocab_rollback(entry_id: int, rev_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Phase 6: restore a snapshot (journals pre-restore state, bumps version)."""
    r = _owned_vocabulary(db, user.id, entry_id)
    previous = r.term
    rev = db.query(models.ProfileRevision).filter(
        models.ProfileRevision.id == rev_id, models.ProfileRevision.user_id == user.id,
        models.ProfileRevision.entity == "vocab", models.ProfileRevision.entity_id == entry_id).first()
    if rev is None:
        raise HTTPException(status_code=404, detail="Entry or revision not found")
    db.add(models.ProfileRevision(user_id=user.id, entity="vocab", entity_id=r.id,
                                  snapshot={"term": r.term, "language": r.language,
                                            "category": r.category, "status": r.status,
                                            "version": r.version}))
    snap = rev.snapshot or {}
    r.term = snap.get("term", r.term)
    r.normalized = normalize_term(r.term)
    if db.query(models.VocabularyEntry.id).filter(
            models.VocabularyEntry.user_id == user.id, models.VocabularyEntry.normalized == r.normalized,
            models.VocabularyEntry.id != r.id).first():
        raise HTTPException(409, "That vocabulary entry already exists")
    r.language = snap.get("language", r.language)
    r.category = snap.get("category", r.category)
    r.status = snap.get("status", r.status)
    r.version += 1
    _sync_vocabulary_events(db, r, previous)
    db.commit()
    return {"id": r.id, "term": r.term, "version": r.version}


@router.delete("/vocabulary/{entry_id}")
def delete_vocab(entry_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    r = _owned_vocabulary(db, user.id, entry_id)
    _sync_vocabulary_events(db, r, r.term, forget=True)
    db.query(models.ProfileRevision).filter_by(user_id=user.id, entity="vocab", entity_id=r.id).delete()
    db.delete(r)
    db.commit()
    return {"deleted": entry_id}


# --- Memory ---
@router.get("/personalization/review")
def personalization_review(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Phase 7: everything the system learned about this user, with the
    actions each item supports. Correction patterns are a ranked derived
    view (nothing stored separately); calibration is storage-only."""
    return personalization_service.review(db, user.id)


@router.get("/memory")
def list_memory(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(models.CommMemory).filter(models.CommMemory.user_id == user.id).order_by(models.CommMemory.id.desc()).limit(100).all()
    return [{"id": r.id, "kind": r.kind, "content": r.content, "language": r.language,
             "source": r.source, "provenance": r.provenance, "version": r.version} for r in rows]


@router.post("/memory")
def add_memory(body: schemas.MemoryIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    prefs = db.query(models.UserPreference).filter(models.UserPreference.user_id == user.id).first()
    if prefs and not prefs.learning_enabled and body.kind != "phrase":
        raise HTTPException(status_code=403, detail="Learning is disabled in preferences")
    m = models.CommMemory(user_id=user.id, kind=body.kind, content=body.content, language=body.language)
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"id": m.id}


@router.patch("/memory/{entry_id}")
def edit_memory(entry_id: int, body: schemas.MemoryPatch, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Phase 5: every saved entry is editable (edits bump version)."""
    r = db.query(models.CommMemory).filter(models.CommMemory.id == entry_id, models.CommMemory.user_id == user.id).first()
    if r is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    db.add(models.ProfileRevision(user_id=user.id, entity="memory", entity_id=r.id,
                                  snapshot={"kind": r.kind, "content": r.content,
                                            "language": r.language, "version": r.version}))
    if body.kind is not None:
        r.kind = body.kind
    if body.content is not None:
        r.content = body.content
    if body.language is not None:
        r.language = body.language
    r.version += 1
    db.commit()
    return {"id": r.id, "version": r.version}


@router.get("/memory/{entry_id}/revisions")
def memory_revisions(entry_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(models.ProfileRevision).filter(
        models.ProfileRevision.user_id == user.id, models.ProfileRevision.entity == "memory",
        models.ProfileRevision.entity_id == entry_id).order_by(models.ProfileRevision.id.desc()).all()
    return [{"id": x.id, "snapshot": x.snapshot, "created_at": x.created_at} for x in rows]


@router.post("/memory/{entry_id}/rollback/{rev_id}")
def memory_rollback(entry_id: int, rev_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    r = db.query(models.CommMemory).filter(models.CommMemory.id == entry_id, models.CommMemory.user_id == user.id).first()
    rev = db.query(models.ProfileRevision).filter(
        models.ProfileRevision.id == rev_id, models.ProfileRevision.user_id == user.id,
        models.ProfileRevision.entity == "memory", models.ProfileRevision.entity_id == entry_id).first()
    if r is None or rev is None:
        raise HTTPException(status_code=404, detail="Entry or revision not found")
    db.add(models.ProfileRevision(user_id=user.id, entity="memory", entity_id=r.id,
                                  snapshot={"kind": r.kind, "content": r.content,
                                            "language": r.language, "version": r.version}))
    snap = rev.snapshot or {}
    r.kind = snap.get("kind", r.kind)
    r.content = snap.get("content", r.content)
    r.language = snap.get("language", r.language)
    r.version += 1
    db.commit()
    return {"id": r.id, "version": r.version}


@router.delete("/memory/{entry_id}")
def delete_memory(entry_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    r = db.query(models.CommMemory).filter(models.CommMemory.id == entry_id, models.CommMemory.user_id == user.id).first()
    if r is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    db.query(models.ProfileRevision).filter_by(user_id=user.id, entity="memory", entity_id=r.id).delete()
    db.delete(r)
    db.commit()
    return {"deleted": entry_id}


@router.post("/memory/export")
def export_memory(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    vocab = list_vocab(user, db)
    memory = list_memory(user, db)
    approved = db.query(models.ApprovedMessage).filter(models.ApprovedMessage.user_id == user.id).all()
    cards = db.query(models.CommCard).filter(models.CommCard.user_id == user.id).all()
    return {"vocabulary": vocab, "memory": memory,
            "personalization": personalization_service.review(db, user.id),
            "approved": [{"text": a.final_text, "language": a.language} for a in approved],
            "cards": [{"label": c.label, "label_native": c.label_native, "language": c.language,
                       "emoji": c.emoji, "category": c.category, "phrase": c.phrase,
                       "favorite": c.favorite} for c in cards]}


def _owned_correction(db, user_id, correction_id):
    row = db.query(models.Correction).filter_by(id=correction_id, user_id=user_id).first()
    if row is None:
        raise HTTPException(404, "Correction not found")
    return row


@router.post("/personalization/corrections")
def add_correction(body: schemas.CorrectionCreateIn,
                   user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    if not body.confirmed or not body.original_text.strip() or not body.corrected_text.strip():
        raise HTTPException(422, "Explicit confirmation of both spellings is required")
    prefs = db.get(models.UserPreference, user.id)
    if prefs and (not prefs.learning_enabled or not prefs.use_personalization):
        raise HTTPException(403, "Enable contextual personalization and learning to save a correction")
    row = models.Correction(user_id=user.id, original_text=body.original_text.strip(),
        corrected_text=body.corrected_text.strip(), kind="edit", provenance="user-approved")
    db.add(row)
    db.commit()
    return {"id": row.id}


def _forget_correction_events(db, user_id, row):
    # Legacy events have no source ID; remove matching text snapshots as well.
    for event in db.query(models.LearningEvent).filter(
        models.LearningEvent.user_id == user_id,
        models.LearningEvent.kind.in_(["correction", "pattern"])).all():
        d = event.detail or {}
        if d.get("correction_id") == row.id or (not d.get("correction_id") and
                (d.get("context") == row.corrected_text[:200] or d.get("phrase") == row.corrected_text[:200])):
            db.delete(event)


@router.patch("/personalization/corrections/{correction_id}")
def edit_correction(correction_id: int, body: schemas.CorrectionEditIn,
                    user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    row = _owned_correction(db, user.id, correction_id)
    if not body.confirmed or not body.corrected_text.strip():
        raise HTTPException(422, "Explicit confirmation of non-empty correction text is required")
    _forget_correction_events(db, user.id, row)
    row.corrected_text = body.corrected_text.strip()
    row.provenance = "user-approved"
    row.kind = "edit"
    # Correction rows are the authority. No stale event can recreate an old alias.
    db.commit()
    return {"id": row.id, "corrected_text": row.corrected_text}


@router.delete("/personalization/corrections/{correction_id}")
def delete_correction(correction_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    row = _owned_correction(db, user.id, correction_id)
    _forget_correction_events(db, user.id, row)
    db.delete(row)
    db.commit()
    return {"deleted": correction_id, "note": "Separate approved communication history is retained; disable history use to exclude it."}
