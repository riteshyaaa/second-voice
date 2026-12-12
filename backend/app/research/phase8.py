"""Phase 8 private multilingual scoring helpers, not an effectiveness claim."""
import re
import unicodedata
from collections import defaultdict

from .phase3 import score
from ..services.reconstruction_service import _negation_set


LANGUAGES = {"en", "hi", "hinglish"}


def _decimal_runs(text: str) -> list[str]:
    return ["".join(str(unicodedata.decimal(char)) for char in group)
            for group in re.findall(r"\d+", text)]


def _blank() -> dict:
    return {"attempted": 0, "successful": 0, "failed": 0, "empty": 0,
            "skipped": 0, "language_id_annotated": 0, "language_id_correct": 0,
            "annotated_entities": 0, "retained_entities": 0,
            "number_cases": 0, "number_cases_preserved": 0,
            "negation_cases": 0, "negation_cases_preserved": 0,
            "strict_word_errors": 0, "strict_word_units": 0,
            "normalized_word_errors": 0, "normalized_word_units": 0,
            "strict_character_errors": 0, "strict_character_units": 0,
            "normalized_character_errors": 0, "normalized_character_units": 0}


def summarize(rows: list[dict]) -> dict:
    """Aggregate locked private rows; never emit hypotheses or small-group text.

    Each row needs language and status. Successful rows need reference and
    hypothesis. Entity labels and expected language must be independently
    annotated. Missing annotations are excluded from their denominator.
    """
    groups = defaultdict(_blank)
    for row in rows:
        language = row.get("language")
        status = row.get("status")
        if language not in LANGUAGES or status not in {"success", "failed", "empty", "skipped"}:
            raise ValueError("invalid Phase 8 evaluation row")
        out = groups[language]
        out["attempted"] += 1
        out[status if status != "success" else "successful"] += 1
        if status != "success":
            continue
        reference, hypothesis = row.get("reference"), row.get("hypothesis")
        if not isinstance(reference, str) or not isinstance(hypothesis, str) or not hypothesis.strip():
            raise ValueError("successful row needs nonempty text and reference")
        metrics = score(reference, hypothesis, language)
        for name, prefix in (("strict_wer", "strict_word"), ("normalized_wer", "normalized_word"),
                             ("strict_cer", "strict_character"), ("normalized_cer", "normalized_character")):
            out[f"{prefix}_errors"] += metrics[name]["errors"]
            out[f"{prefix}_units"] += metrics[name]["reference_units"]
        expected = row.get("expected_language")
        if expected is not None:
            if expected not in LANGUAGES | {"unknown"}:
                raise ValueError("invalid independent language annotation")
            out["language_id_annotated"] += 1
            out["language_id_correct"] += row.get("reported_language") == expected
        entities = row.get("entities")
        if entities is not None:
            if not isinstance(entities, list) or not all(isinstance(e, str) and e for e in entities):
                raise ValueError("invalid entity annotations")
            out["annotated_entities"] += len(entities)
            out["retained_entities"] += sum(e.casefold() in hypothesis.casefold() for e in entities)
        out["number_cases"] += 1
        out["number_cases_preserved"] += _decimal_runs(reference) == _decimal_runs(hypothesis)
        out["negation_cases"] += 1
        out["negation_cases_preserved"] += bool(_negation_set(reference)) == bool(_negation_set(hypothesis))
    return {"by_language": dict(groups), "metric_policy": "phase3-nfc-casefold-punctuation-1",
            "language_id_policy": "independent utterance labels only; no segment or boundary score",
            "semantic_policy": "literal annotated entities and lexical number/negation presence; no meaning correctness"}
