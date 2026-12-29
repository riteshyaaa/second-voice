"""Pydantic request/response schemas (strict validation at the API boundary)."""
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Literal


class PasswordInput(BaseModel):
    @field_validator("password", check_fields=False)
    @classmethod
    def bcrypt_limit(cls, value: str):
        if len(value.encode()) > 72:
            raise ValueError("Password exceeds 72 bytes")
        return value


class RegisterIn(PasswordInput):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(default="", max_length=120)


class LoginIn(PasswordInput):
    email: EmailStr
    password: str = Field(max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SessionIn(BaseModel):
    title: str = Field(default="Untitled session", max_length=200)
    language: str = Field(default="en", max_length=16)


class AudioMetaIn(BaseModel):
    mime: str = "audio/wav"
    duration_s: float = 0.0
    consent_stored: bool = False


RecognitionProvider = Literal["local-whisper", "local-tinyasr", "meta-asr", "openai", "sarvam"]
ReasoningProvider = Literal["local-rules", "meta", "openai", "anthropic"]


class TranscribeIn(BaseModel):
    audio_id: int
    asr_provider: RecognitionProvider | None = None
    enhance_audio: bool = Field(default=False, strict=True)
    check_short: bool = Field(default=False, strict=True)
    language_hint: str = Field(default="auto", max_length=16)
    keywords: list[str] = Field(default_factory=list, max_length=50)
    allow_external_processing: bool = Field(default=False, strict=True)


class CompareIn(TranscribeIn):
    force_secondary: bool = False


class ReconstructIn(BaseModel):
    transcript_id: int
    user_request: str = Field(default="", max_length=2000)
    allow_external_processing: bool = Field(default=False, strict=True)
    reasoning_provider: ReasoningProvider | None = None
    local_only: bool = Field(default=False, strict=True)


class AlternativesIn(BaseModel):
    transcript_id: int
    count: int = Field(default=3, ge=1, le=5)


class ConfirmIn(BaseModel):
    transcript_id: int | None = None
    suggestion_id: int | None = None
    final_text: str = Field(min_length=1, max_length=5000)
    language: str = Field(default="en", max_length=16)
    source: str = Field(default="accepted", max_length=24)
    save_as_learning: bool = False
    force: bool = False  # Phase 8: explicit override of clarification blockers
    review_revision: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")


class ClarifyAnswerIn(BaseModel):
    question_id: str = Field(max_length=16)
    kind: str = Field(max_length=16)  # select|type|saved_phrase|skip
    value: str | None = Field(default=None, max_length=200)
    draft: str | None = Field(default=None, max_length=5000)
    review_revision: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")


class FeedbackIn(BaseModel):
    suggestion_id: int | None = None
    transcript_id: int | None = None
    final_text: str = Field(min_length=1, max_length=5000)
    kind: Literal["edit", "accept", "reject"] = "edit"
    save: bool = True


class VocabIn(BaseModel):
    term: str = Field(min_length=1, max_length=200)
    language: str = Field(default="en", max_length=16)
    category: str = Field(default="word", max_length=40)


class MemoryIn(BaseModel):
    kind: str = Field(default="phrase", max_length=40)
    content: str = Field(min_length=1, max_length=5000)
    language: str = Field(default="en", max_length=16)


class VocabPatch(BaseModel):
    term: str | None = Field(default=None, min_length=1, max_length=200)
    language: str | None = Field(default=None, max_length=16)
    category: str | None = Field(default=None, max_length=40)
    status: str | None = Field(default=None, max_length=16)  # approved|provisional


class MemoryPatch(BaseModel):
    kind: str | None = Field(default=None, max_length=40)
    content: str | None = Field(default=None, min_length=1, max_length=5000)
    language: str | None = Field(default=None, max_length=16)


class CardReview(BaseModel):
    model_config = {"extra": "forbid"}
    phrase: str = Field(min_length=1, max_length=500)
    language: str = Field(min_length=1, max_length=16)


class CardIn(BaseModel):
    label: str = Field(min_length=1, max_length=200)
    label_native: str | None = Field(default=None, max_length=200)
    language: str = Field(default="en", max_length=16)
    emoji: str = Field(default="", max_length=16)
    category: str = Field(default="personal", max_length=24)
    phrase: str = Field(min_length=1, max_length=500)


class CardPatch(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=200)
    label_native: str | None = Field(default=None, max_length=200)
    language: str | None = Field(default=None, max_length=16)
    emoji: str | None = Field(default=None, max_length=16)
    category: str | None = Field(default=None, max_length=24)
    phrase: str | None = Field(default=None, min_length=1, max_length=500)
    favorite: bool | None = None


class SpeechOptions(BaseModel):
    prefer_browser: bool = False
    model_config = {"extra": "forbid", "strict": True}
    provider: Literal["device", "configured"] = "configured"
    expected_provider: Literal["azure", "google"] | None = None
    voice: str = Field(default="", max_length=120, pattern=r"^[^<>&\x00-\x1f]*$")
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    allow_external_processing: bool = False


class SynthesizeIn(SpeechOptions):
    approved_message_id: int = Field(gt=0)


class PreviewIn(SpeechOptions):
    language: Literal["en", "hi", "hinglish"] = "en"


class AuthoredIn(BaseModel):
    model_config = {"extra": "forbid"}
    language: Literal["en", "hi", "hinglish"]
    final_text: str = Field(min_length=1, max_length=1000)
    confirm: bool = Field(strict=True)

    @field_validator("confirm")
    @classmethod
    def require_confirmation(cls, value):
        if not value:
            raise ValueError("Confirmation required")
        return value


class TranslateIn(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    target: str = Field(max_length=16)
    allow_external_processing: bool = False


class TransliterateIn(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    target_script: Literal["native", "roman"]


class PreferencesIn(BaseModel):
    preferred_language: Literal["auto", "en", "hi", "hinglish", "bn", "ta", "te", "kn", "ml", "gu", "pa"] | None = None
    output_language: Literal["en", "hi", "hinglish", "bn", "ta", "te", "kn", "ml", "gu", "pa"] | None = None
    script: Literal["native", "roman", "mixed"] | None = None
    tts_voice: str | None = Field(None, max_length=120, pattern=r"^[^<>&\x00-\x1f]*$")
    tts_speed: float | None = Field(None, ge=0.5, le=2, strict=True)
    tts_pitch: float | None = Field(None, ge=0.5, le=2, strict=True)
    tts_volume: float | None = Field(None, ge=0, le=1, strict=True)
    tts_provider: Literal["device", "configured"] | None = None
    learning_enabled: bool | None = None
    use_personalization: bool | None = None
    cloud_personalization: bool | None = None
    save_rejections: bool | None = None
    use_history: bool | None = None
    audio_retention_days: int | None = Field(default=None, ge=1, le=365)
    font_scale: float | None = None
    reduced_motion: bool | None = None
    high_contrast: bool | None = None


class SuggestionOut(BaseModel):
    original_text: str
    proposed_text: str
    explanation: str
    changed_words: list[dict] = []
    alternatives: list[str] = []
    needs_clarification: bool = False
    clarification_question: str = ""
    abstained: bool = False
    meaning_risk: str = "low"
    provider: str = "dev-fallback"
    model_version: str = ""


class RestorationJobIn(BaseModel):
    beam: int = Field(default=5, ge=1, le=20)


class PipelineDemoIn(BaseModel):
    transcript: str = Field(min_length=1, max_length=5000)
    allow_external_processing: bool = False


class CorrectionEditIn(BaseModel):
    corrected_text: str = Field(min_length=1, max_length=5000)
    confirmed: bool = False


class CorrectionCreateIn(CorrectionEditIn):
    original_text: str = Field(min_length=1, max_length=500)


class CalibrationIn(BaseModel):
    audio_id: int
    prompt_text: str = Field(default="", max_length=500)
    reference_text: str = Field(min_length=1, max_length=500)
    language: Literal["en", "hi", "hinglish"] = "en"
    storage_consent: bool = False
    reference_confirmed: bool = False
    training_consent: bool = False

    @field_validator("reference_text")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("Reference text must not be blank")
        return value.strip()


class TrainingConsentIn(BaseModel):
    granted: bool
