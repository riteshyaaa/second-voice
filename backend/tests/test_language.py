"""Language detect: en/hi/hinglish + preservation (no auto-translate)."""
from app.services import language_service as ls
from app.services.asr_providers import _provider_language_hint


def test_hindi_devanagari():
    assert ls.detect_language("मुझे मदद चाहिए")["language"] == "hi"


def test_hinglish_code_switch():
    r = ls.detect_language("mujhe doctor se milna hai tomorrow")
    assert r["language"] == "hinglish" and r["code_switch"] is True


def test_english():
    assert ls.detect_language("I need some water please")["language"] == "en"


def test_hinglish_provider_hint_uses_auto_detection():
    assert _provider_language_hint("hinglish") == "auto"
    assert _provider_language_hint("hi") == "hi"
    assert _provider_language_hint("en") == "en"


def test_unsupported_latin_remains_unknown():
    # Script is not language evidence; Marathi cannot be called English.
    result = ls.detect_language("mala pani pahije")
    assert result["language"] == "unknown" and result["ambiguous"]


def test_short_and_mixed_script_are_advisory():
    assert ls.detect_language("")["language"] == "unknown"
    assert ls.detect_language("१२३") ["language"] == "unknown"
    result = ls.detect_language("मुझे water चाहिए")
    assert result["language"] == "hinglish"
    assert result["script"] == "mixed"


def test_normalization_keeps_critical_unicode_and_source():
    original = "  नहीं  १२  mg  A\u0301arav?  "
    assert ls.display_normalize(original) == "नहीं १२ mg Áarav?"
    assert original.startswith("  ")
    assert ls.NORMALIZATION_VERSION == "phase8-nfc-whitespace-1"


def test_translation_guards_hindi_arabic_digits_and_negation():
    assert any("numbers changed" in w for w in ls.translation_guards("१२ mg", "١٣ mg"))
    assert any("negation" in w for w in ls.translation_guards("मत जाओ", "go"))


def test_transliteration_is_separate_and_refuses_unmapped_words():
    result = ls.transliterate_preview("मुझे मदद चाहिए", "roman")
    assert result["available"] and result["preview"] == "mujhe madad chahiye"
    assert result["original"] == "मुझे मदद चाहिए"
    assert ls.transliterate_preview("mujhe Aarav", "native")["available"] is False
    assert ls.transliterate_preview("मुझे help", "roman")["available"] is False


def test_explicit_translation_keeps_original():
    out = ls.translate_explicit("मुझे मदद चाहिए", "en")
    assert out["text"] == "I need help."
    # unknown mapping preserves original, never invents
    out2 = ls.translate_explicit("xyzzy blorp", "hi")
    assert out2["text"] == "xyzzy blorp"
