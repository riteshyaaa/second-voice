"""Second Voice API — assistive communication, evidence-first, confirm-before-speak."""
import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import auth, cards, evaluation, feedback, languages, memory, reconstruction, restoration, sessions, settings, speech, transcription
from .core.config import settings as cfg
from .core.database import SessionLocal, init_db
from .core.logging import log, new_trace
from .middleware.rate_limit import AuthRateLimitMiddleware
from .middleware.upload_limits import UploadLimitsMiddleware

app = FastAPI(title="Second Voice API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in cfg.CORS_ORIGINS.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(AuthRateLimitMiddleware)
app.add_middleware(UploadLimitsMiddleware)


@app.middleware("http")
async def trace(request, call_next):
    trace_id = new_trace()
    try:
        response = await call_next(request)
    except Exception:
        log.exception("unhandled trace=%s %s %s", trace_id, request.method, request.url.path)
        raise
    response.headers["X-Trace-Id"] = trace_id
    return response


@app.on_event("startup")
def startup():
    init_db()
    from .services.audio_service import assert_storage_consent_integrity, purge_expired_audio

    with SessionLocal() as db:
        assert_storage_consent_integrity(db)
        purged = purge_expired_audio(db)
    if purged:
        log.info("Expired consented recordings removed: %s", purged)
    if cfg.JWT_SECRET == "dev-only-secret-change-me-32-chars-minimum":
        log.warning("JWT_SECRET is the dev default — set a real secret before any shared deployment")
    log.info("Second Voice API up (META live: %s)", bool(cfg.META_API_KEY))


@app.on_event("startup")
async def start_retention_worker():
    async def retention_loop():
        from .services.audio_service import purge_expired_audio

        while True:
            await asyncio.sleep(3600)
            try:
                def purge():
                    with SessionLocal() as db:
                        return purge_expired_audio(db)
                purged = await asyncio.to_thread(purge)
                if purged:
                    log.info("Expired consented recordings removed: %s", purged)
            except Exception:
                log.exception("Audio retention cleanup failed")

    app.state.retention_task = asyncio.create_task(retention_loop())


@app.on_event("shutdown")
async def stop_retention_worker():
    task = getattr(app.state, "retention_task", None)
    if task is not None:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


@app.get("/healthz")
def healthz():
    from .services import meta_asr_service

    st = meta_asr_service.status()
    return {"ok": True, "asr_provider": st.name, "asr_live": st.live, "tts_provider": cfg.TTS_PROVIDER}


for r in (auth.router, sessions.router, transcription.router, reconstruction.router,
          languages.router, memory.router, feedback.router, speech.router, settings.router,
          evaluation.router, cards.router, restoration.router):
    app.include_router(r)
