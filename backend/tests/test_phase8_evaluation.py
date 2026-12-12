from app.research.phase8 import summarize


def test_multilingual_summary_preserves_denominators_and_annotations():
    result = summarize([
        {"language": "hi", "status": "success", "reference": "मुझे १२ गोली नहीं चाहिए",
         "hypothesis": "मुझे 13 गोली चाहिए", "expected_language": "hi", "reported_language": "hi",
         "entities": ["मुझे"]},
        {"language": "hi", "status": "failed"},
        {"language": "hinglish", "status": "empty"},
    ])
    hi = result["by_language"]["hi"]
    assert (hi["attempted"], hi["successful"], hi["failed"]) == (2, 1, 1)
    assert (hi["language_id_annotated"], hi["language_id_correct"]) == (1, 1)
    assert hi["annotated_entities"] == hi["retained_entities"] == 1
    assert hi["number_cases_preserved"] == 0
    assert hi["negation_cases_preserved"] == 0
    assert result["by_language"]["hinglish"]["empty"] == 1


def test_unannotated_language_id_has_zero_denominator():
    result = summarize([{"language": "en", "status": "success", "reference": "I need help",
                         "hypothesis": "I need help", "reported_language": "en"}])
    assert result["by_language"]["en"]["language_id_annotated"] == 0
