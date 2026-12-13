import json

import pytest
from pydantic import ValidationError

from app.research import phase15, phase19


def inputs():
    exp = phase15.fixture(19)
    return exp, {p.sample_id: phase19.Observation(storage=True, evaluation=True,
                 characteristic="quiet", baseline_probability=0.8) for p in exp.pairs}


def test_private_pair_and_missing():
    exp, meta = inputs()
    a, b = [phase19.analyze(exp, meta, frozenset()) for _ in range(2)]
    for key in ("analysis_sha256", "experiment_sha256", "report"):
        assert a[key] == b[key]
    val, test = a["report"]["results"].values()
    assert val["overall"]["candidate"]["failed"] == 1
    assert val["both_scored"]["n"] == 1
    assert val["both_scored"]["comparison"]["candidate_minus_baseline"]["strict_wer"] == 1
    assert val["detail"]["candidate"]["missing_probability"] == 1
    assert val["detail"]["candidate"]["fixture_brier"] is None
    assert val["detail"]["baseline"]["fixture_brier"] == pytest.approx(.04)
    assert test["characteristic"]["quiet"]["candidate"]["abstention_rate"] == .5
    assert test["speaker"]["p2"]["baseline"]["exact_match"]["count"] == 2
    assert test["languages"]["hi"]["candidate"]["abstained"] == 1
    assert test["detail"]["candidate"]["edits"]["strict_wer"] == {
        "insertions": 0, "deletions": 3, "substitutions": 1}
    public = phase19.rehearsal()
    assert set(public["results"].values()) == {"suppressed"}
    assert "please wait" not in json.dumps(public)


@pytest.mark.parametrize("field", ["storage", "evaluation", "withdrawn", "missing"])
def test_denied_before_tracking(field, monkeypatch):
    exp, meta = inputs()
    monkeypatch.setattr(phase15, "track", lambda _: pytest.fail("tracked"))
    if field == "missing":
        del meta["s20"]
    elif field != "withdrawn":
        meta["s20"] = meta["s20"].model_copy(update={field: False})
    with pytest.raises(ValueError if field == "missing" else PermissionError):
        phase19.analyze(exp, meta, frozenset({"p2"} if field == "withdrawn" else set()))


@pytest.mark.parametrize("field,i", [("speaker_id", "s10"), ("audio_sha256", "s10"),
                                     ("audio_sha256", "s21"), ("sample_id", "s21")])
def test_leaks(field, i):
    exp, meta = inputs()
    source = next(p for p in exp.pairs if p.sample_id == i)
    pairs = tuple(p.model_copy(update={field: getattr(source, field)}) if p.sample_id == "s20"
                  else p for p in exp.pairs)
    with pytest.raises(ValueError):
        phase19.analyze(exp.model_copy(update={"pairs": pairs}), meta, frozenset())


@pytest.mark.parametrize("stage", ["original", "proposal", "confirmed"])
def test_annotation(stage):
    row = phase19.Annotation(stage=stage, first="changed", second="preserved")
    assert row.decision(True) == "pending"
    resolved = phase19.Annotation(**{**row.model_dump(), "adjudication": "changed"})
    assert resolved.decision(True) == "changed"
    assert resolved.decision(False) == "unknown"
    with pytest.raises(ValidationError):
        phase19.Observation(storage=True, evaluation=True, candidate_probability=1.1)
