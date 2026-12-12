"""Second Voice API — assistive communication, evidence-first, confirm-before-speak."""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .api import adaptation, calibration, auth, cards, evaluation, feedback, languages, memory, reconstruction, restoration, sessions, settings, speech, streaming, transcription
from .core.config import settings as cfg
from .core.database import SessionLocal, engine, init_db
from .core import coordination
from .core.logging import log, new_trace
from .core.errors import error_response, http_error, validation_error, internal_error
from .middleware.rate_limit import AuthRateLimitMiddleware
from .middleware.upload_limits import UploadLimitsMiddleware

@asynccontextmanager
async def lifespan(application: FastAPI):
    startup()
    await start_retention_worker()
    try:
        yield
    finally:
        await stop_retention_worker()


app = FastAPI(title="Second Voice API", version="1.0.0", lifespan=lifespan)
app.add_exception_handler(HTTPException, http_error)
app.add_exception_handler(RequestValidationError, validation_error)
app.add_exception_handler(Exception, internal_error)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in cfg.CORS_ORIGINS.split(",")],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "PATCH", "PUT"],
    allow_headers=["Authorization", "Content-Type", "X-SV-Session", "X-SV-Browser", "X-Audio-Storage-Consent", "Idempotency-Key"],
)
app.add_middleware(AuthRateLimitMiddleware)
app.add_middleware(UploadLimitsMiddleware)
if cfg.APP_ENV == "production" or cfg.TRUSTED_HOSTS:
    from starlette.middleware.trustedhost import TrustedHostMiddleware
    from urllib.parse import urlsplit
    hosts = ([h.strip() for h in cfg.TRUSTED_HOSTS.split(",")] if cfg.TRUSTED_HOSTS else
             [urlsplit(o.strip()).hostname for o in cfg.CORS_ORIGINS.split(",")])
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts, www_redirect=False)


@app.middleware("http")
async def trace(request, call_next):
    trace_id = new_trace()
    request.state.request_id = trace_id
    origins = request.headers.getlist("origin")
    allowed = [o.strip() for o in cfg.CORS_ORIGINS.split(",")]
    if cfg.APP_ENV == "production" and request.url.scheme != "https" and request.url.path not in {"/healthz", "/readyz"}:
        response = error_response(request, 403, "HTTPS_REQUIRED", "Secure connection required.")
    elif (origins and (len(origins) != 1 or origins[0] not in allowed)) or (
            "x-sv-browser" in request.headers and not origins and request.headers.get("sec-fetch-site") != "same-origin"):
        response = error_response(request, 403, "INVALID_ORIGIN", "Browser origin denied.")
    else:
        response = await call_next(request)
    route = getattr(request.scope.get("route"), "name", "")
    key = getattr(request.state, "session_key", None)
    if key and route not in {"logout", "delete_all"} and 200 <= response.status_code < 300:
        from .core.security import identity
        try:
            active = await asyncio.to_thread(identity, key)
        except HTTPException:
            response = error_response(request, 503, "AUTH_UNAVAILABLE", "Please retry.")
        else:
            if active is None:
                response = error_response(request, 401, "SESSION_REVOKED", "Sign in again.")
    if route in {"login", "register", "logout", "export_all", "delete_all", "patch_prefs"}:
        log.info("audit action=%s status=%d request=%s", route, response.status_code, trace_id)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Trace-Id"] = trace_id
    response.headers["X-Request-Id"] = trace_id
    # The API serves account-bound content. Only the separate frontend owns
    # public offline assets. Health probes must also reflect current state.
    response.headers["Cache-Control"] = "no-store"
    return response


def startup():
    init_db()
    from .services.audio_service import assert_storage_consent_integrity, purge_expired_audio

    with SessionLocal() as db:
        assert_storage_consent_integrity(db)
        purged = purge_expired_audio(db)
        from .services.adaptation import recover_interrupted
        if not coordination.shared:
            recover_interrupted(db)
    if purged:
        log.info("Expired consented recordings removed: %s", purged)
    if cfg.JWT_SECRET == "dev-only-secret-change-me-32-chars-minimum":
        log.warning("JWT_SECRET is the dev default — set a real secret before any shared deployment")
    log.info("api_started meta_configured=%s restoration_enabled=%s", bool(cfg.META_API_KEY), cfg.RESTORATION_ENABLED)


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
                log.error("audio_retention_cleanup_failed")

    async def dispatch_loop():
        from .services.adaptation import dispatch_once
        while True:
            try:
                await asyncio.to_thread(dispatch_once)
            except Exception:
                log.error("adaptation_dispatch_failed")
            await asyncio.sleep(2)

    if coordination.shared and cfg.APP_ENV != "production":
        app.state.dispatch = asyncio.create_task(dispatch_loop())
    app.state.retention_task = asyncio.create_task(retention_loop())


async def stop_retention_worker():
    dispatcher = getattr(app.state, "dispatch", None)
    if dispatcher:
        dispatcher.cancel()
        await asyncio.gather(dispatcher, return_exceptions=True)
    task = getattr(app.state, "retention_task", None)
    if task is not None:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    coordination.pool.dispose()
    engine.dispose()


@app.get("/healthz")
async def healthz():
    from .services import asr_orchestration, asr_providers

    try:
        provider = asr_providers.get_provider(cfg.PRIMARY_ASR_PROVIDER)
        readiness = await provider.readiness()
    except ValueError:
        readiness = {"configured": False, "model_ready": False,
                     "inference_verified": False, "detail": "invalid primary provider configuration"}
    health = asr_orchestration.provider_health().get(cfg.PRIMARY_ASR_PROVIDER, {})
    return {"ok": True, "asr_provider": cfg.PRIMARY_ASR_PROVIDER,
            "asr_live": bool(readiness["model_ready"]),
            "asr_configured": readiness["configured"],
            "asr_model_ready": readiness["model_ready"],
            "asr_inference_successes_since_start": health.get("inference_successes_since_start", 0),
            "asr_circuit_open": health.get("circuit_open", False),
            "asr_detail": readiness["detail"], "tts_provider": cfg.TTS_PROVIDER}


@app.get("/readyz")
def readyz():
    from sqlalchemy import text

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:
        from fastapi import HTTPException as FastAPIHTTPException
        raise FastAPIHTTPException(status_code=503, detail={"code": "DATABASE_UNAVAILABLE",
            "message": "Database is unavailable.", "retryable": True}) from exc
    return {"ready": True, "database": "available", "research_inference_enabled": cfg.RESTORATION_ENABLED}


for r in (adaptation.router, calibration.router, auth.router, sessions.router, transcription.router, reconstruction.router,
          languages.router, memory.router, feedback.router, speech.router, settings.router,
          evaluation.router, cards.router, restoration.router, streaming.router):
    app.include_router(r)
