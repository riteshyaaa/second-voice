from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..core.config import SUPPORTED_LANGUAGES
from ..core.database import get_db
from ..core.deps import current_user, expensive_operation
from ..services import language_service, muse_spark_service, tts_service
from ..core.config import settings
from ..core.providers import meta_available
from ..services.asr_providers import get_provider

router = APIRouter(prefix="/api/v1/languages", tags=["languages"])


@router.get("")
def supported():
    providers = [get_provider("meta-asr").capabilities()]
    if settings.LOCAL_TINYASR_DIR.strip():
        providers.append(get_provider("local-tinyasr").capabilities())
    try:
        providers.append(get_provider("local-whisper").capabilities())
    except ValueError:
        pass
    return {"languages": SUPPORTED_LANGUAGES, "stored_language_codes": SUPPORTED_LANGUAGES,
            "verified_communication_languages": [],
            "scripts": ["native", "roman", "mixed"],
            "tts": {"registry": tts_service.capabilities(), "provider": settings.TTS_PROVIDER,
                    "voice_options": {language: tts_service.voices_for(language) for language in ("en", "hi", "hinglish")},
                    "live_pronunciation_verified": False, "mixed_language_pronunciation_verified": False},
            "capabilities": [{"provider": p.name, "accepted_hints": p.languages,
                              "language_identification": p.language_identification,
                              "explicit_language_hints": p.explicit_language_hints,
                              "automatic_language_detection": p.automatic_language_detection,
                              "multilingual_recognition": p.multilingual_recognition,
                              "code_switching": p.code_switching,
                              "transliteration": p.transliteration,
                              "translation": p.translation,
                              "streaming": p.streaming,
                              "chunked_incremental_batch": p.chunked_incremental_batch,
                              "evidence": p.language_evidence} for p in providers] +
            ([] if any(p.name == "local-whisper" for p in providers) else
             [{"provider": "local-whisper", "configured": False, "accepted_hints": ["auto", "en", "hi"],
               "language_identification": "unverified", "multilingual_recognition": "unverified",
               "explicit_language_hints": True, "automatic_language_detection": True,
               "code_switching": "unverified", "streaming": False, "chunked_incremental_batch": True,
               "transliteration": "none", "translation": "none",
               "evidence": "Local model path is not configured in this runtime."}])}


@router.post("/detect")
def detect(text: str, user: models.User = Depends(current_user)):
    return language_service.detect_language(text)


@router.post("/transliterate")
def transliterate(body: schemas.TransliterateIn, user: models.User = Depends(current_user)):
    return language_service.transliterate_preview(body.text, body.target_script)


@router.post("/translate")
async def translate(body: schemas.TranslateIn, user: models.User = Depends(expensive_operation), db: Session = Depends(get_db)):
    """Explicit translation. Original is preserved; caller confirms which to speak."""
    if body.target not in SUPPORTED_LANGUAGES:
        raise HTTPException(status_code=422, detail="Unsupported target language.")
    if body.allow_external_processing and meta_available(settings.META_API_KEY):
        db.rollback()
        try:
            text, status = await muse_spark_service.translate(body.text, body.target)
            return {"original": body.text, "translated": text, "provider": status.name, "target": body.target,
                    "translated_available": True,
                    "guard_warnings": language_service.translation_guards(body.text, text)}
        except Exception as exc:
            raise HTTPException(status_code=502, detail={"code": "TRANSLATION_PROVIDER_FAILED",
                "message": "Translation provider failed. The original text is unchanged."}) from exc
    local = language_service.translate_explicit(body.text, body.target)
    return {"original": body.text, "translated": local["text"], "provider": local["provider"],
            "target": body.target, "note": local["note"], "translated_available": local["text"] != body.text,
            "guard_warnings": language_service.translation_guards(body.text, local["text"])}
