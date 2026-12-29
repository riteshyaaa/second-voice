"""Central configuration. All secrets come from the environment — never code."""
from pydantic_settings import BaseSettings
from pydantic import Field, model_validator


class Settings(BaseSettings):
    APP_ENV: str = "development"
    DATABASE_URL: str = "sqlite:///./secondvoice.db"
    JWT_SECRET: str = "dev-only-secret-change-me-32-chars-minimum"
    JWT_ALGORITHM: str = "HS256"
    WRITES_PER_MINUTE: int = Field(default=120, ge=10, le=600)
    SESSION_MINUTES: int = Field(default=30, ge=5, le=60)
    TRUSTED_HOSTS: str = ""

    OPENAI_API_KEY: str = ""
    OPENAI_ASR_MODEL: str = "gpt-transcribe"
    OPENAI_TEXT_MODEL: str = ""
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = ""
    SARVAM_API_KEY: str = ""
    SARVAM_ASR_MODEL: str = "saaras:v4"

    META_API_KEY: str = ""
    PREFER_META_SUGGESTIONS: bool = False
    META_BASE_URL: str = "https://api.meta.ai/v1"
    META_ASR_MODEL: str = "muse-voice-transcribe-1.0"
    META_SPARK_MODEL: str = "muse-spark-1.3"
    META_WONDER_MODEL: str = "muse-wonder-1.0"
    META_IMAGE_MODEL: str = "muse-image-1.0"
    META_RETRIES: int = Field(default=1, ge=0, le=3)
    META_RETRY_BACKOFF_S: float = Field(default=1.0, ge=0, le=10)
    META_TIMEOUT_S: float = Field(default=30.0, gt=0, le=180)

    RATE_LIMIT_PER_MINUTE: int = Field(default=120, ge=1, le=10000)  # shared on PostgreSQL

    SECOND_ASR_ENABLED: bool = False
    SECOND_ASR_PROVIDER: str = ""
    PRIMARY_ASR_PROVIDER: str = "meta-asr"
    LOCAL_FALLBACK_ENABLED: bool = False
    ASR_TIMEOUT_S: float = Field(default=90.0, ge=1, le=300)
    ASR_MAX_CONCURRENT: int = Field(default=1, ge=1, le=4)
    ASR_CIRCUIT_FAILURES: int = Field(default=3, ge=1, le=10)
    ASR_CIRCUIT_RESET_S: float = Field(default=30.0, ge=1, le=600)

    LOCAL_TINYASR_DIR: str = ""
    LOCAL_ASR_MODEL: str = ""  # e.g. Systran/faster-whisper-small; empty = unconfigured
    LOCAL_ASR_DEVICE: str = "cpu"
    LOCAL_ASR_COMPUTE: str = "int8"

    RESTORATION_ENABLED: bool = False
    RESTORATION_S2U_URL: str = "http://inference:8001"
    RESTORATION_CHECKPOINT: str = "wtimit_44spkrs_trained.pt"
    RESTORATION_BEAM: int = 5
    RESTORATION_TIMEOUT_S: float = Field(default=180.0, gt=0, le=600)

    TTS_PROVIDER: str = "webspeech-fallback"
    LOCAL_HINDI_TTS: bool = False
    AZURE_SPEECH_KEY: str = ""
    AZURE_SPEECH_REGION: str = ""
    ELEVENLABS_API_KEY: str = ""
    GOOGLE_TTS_API_KEY: str = ""

    STORAGE_DIR: str = "/data/audio"
    AUDIO_RETENTION_DAYS: int = Field(default=30, ge=1, le=365)
    CORS_ORIGINS: str = "http://localhost:3000"
    LOG_LEVEL: str = "INFO"

    model_config = {"hide_input_in_errors": True, "env_file": ".env", "extra": "ignore"}

    @model_validator(mode="after")
    def validate_environment(self):
        if self.APP_ENV not in {"development", "test", "production"}:
            raise ValueError("APP_ENV must be development, test, or production")
        if self.JWT_ALGORITHM != "HS256":
            raise ValueError("Only HS256 tokens are supported")
        if self.TTS_PROVIDER not in {"google", "azure", "elevenlabs", "webspeech-fallback"}:
            raise ValueError("Unsupported TTS_PROVIDER")
        from urllib.parse import urlsplit
        for origin in self.CORS_ORIGINS.split(","):
            url = urlsplit(origin.strip())
            if (url.scheme not in {"http", "https"} or not url.hostname or "*" in origin
                    or url.username or url.path or url.fragment or url.query):
                raise ValueError("Explicit browser origins required")
        if self.APP_ENV == "production":
            if "*" in self.TRUSTED_HOSTS or self.LOG_LEVEL.upper() == "DEBUG" or self.RATE_LIMIT_PER_MINUTE > 120:
                raise ValueError("Unsafe production settings")
            if not self.DATABASE_URL.startswith(("postgresql://", "postgresql+psycopg://", "postgresql+psycopg2://")):
                raise ValueError("Production requires PostgreSQL")
            from pathlib import PurePosixPath
            from sqlalchemy.engine import make_url
            db = make_url(self.DATABASE_URL)
            if (not db.host or not db.database or not db.username or not db.password
                    or len(db.password.strip()) < 16 or db.password == self.JWT_SECRET
                    or db.password.lower().startswith(("change", "example", "secondvoice", "replace"))):
                raise ValueError("Independent production database credentials required")
            path = PurePosixPath(self.STORAGE_DIR)
            if not path.is_absolute() or ".." in path.parts or len(path.parts) < 3:
                raise ValueError("Dedicated absolute storage directory required")
            if len(set(self.JWT_SECRET.strip())) < 8 or self.JWT_SECRET.lower().startswith(("example", "replace")):
                raise ValueError("Unsafe production secret")
            if self.JWT_SECRET.lower().startswith(("dev-only-", "change-me")) or len(self.JWT_SECRET) < 32:
                raise ValueError("Production requires a unique JWT_SECRET of at least 32 characters")
            origins = [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
            if not origins or any(not origin.startswith("https://") or "localhost" in origin for origin in origins):
                raise ValueError("Production requires explicit HTTPS CORS origins")
            if self.RESTORATION_ENABLED:
                raise ValueError("Research restoration cannot be enabled in production")
            if self.META_API_KEY and not self.META_BASE_URL.startswith("https://"):
                raise ValueError("Production Meta provider requires HTTPS")
            if self.TTS_PROVIDER == "google" and not self.GOOGLE_TTS_API_KEY:
                raise ValueError("Google TTS requires its API key")
            if self.TTS_PROVIDER == "azure" and not (self.AZURE_SPEECH_KEY and self.AZURE_SPEECH_REGION):
                raise ValueError("Azure TTS requires key and region")
            if self.TTS_PROVIDER == "elevenlabs" and not self.ELEVENLABS_API_KEY:
                raise ValueError("ElevenLabs TTS requires its API key")
        return self


settings = Settings()
SUPPORTED_LANGUAGES = ["en", "hi", "hinglish", "bn", "ta", "te", "kn", "ml", "gu", "pa"]
