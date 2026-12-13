"""In-memory engineering rehearsal only. No application data or import interface."""
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Literal

from pydantic import Field

from . import phase3, phase15


class Observation(phase15.Strict):
    storage: bool
    evaluation: bool
    characteristic: Literal["pause", "quiet", "unknown"] = "unknown"
    baseline_probability: float | None = Field(default=None, ge=0, le=1)
    candidate_probability: float | None = Field(default=None, ge=0, le=1)


class Annotation(phase15.Strict):
    stage: Literal["original", "proposal", "confirmed"]
    first: Literal["preserved", "changed", "unknown"]
    second: Literal["preserved", "changed", "unknown"]
    adjudication: Literal["preserved", "changed", "unknown"] | None = None

    def decision(self, independent_reference: bool) -> str:
        if not independent_reference:
            return "unknown"
        if self.first == self.second:
            return self.first
        return self.adjudication or "pending"


def details(pairs: list[phase15.Pair], observations: dict[str, Observation], role: str) -> dict:
    counts = {key: dict.fromkeys(("insertions", "deletions", "substitutions"), 0)
              for key in ("strict_wer", "normalized_wer", "strict_cer", "normalized_cer")}
    squared = []
    responses = 0
    for p in pairs:
        outcome = getattr(p, role)
        if outcome.status == "failure":
            continue
        metrics = phase3.score(p.reference, outcome.hypothesis, p.language)
        for metric, edits in counts.items():
            for edit in edits:
                edits[edit] += metrics[metric][edit]
        if outcome.status == "success" and outcome.hypothesis.strip():
            responses += 1
            prob = getattr(observations[p.sample_id], role + "_probability")
            if prob is not None:
                squared.append((prob - int(metrics["strict_exact"])) ** 2)
    return {"edits": counts, "responses": responses, "probability_n": len(squared),
            "missing_probability": responses - len(squared),
            "fixture_brier": sum(squared) / len(squared) if squared else None}


def analyze(exp: phase15.Experiment, observations: dict[str, Observation],
            withdrawn: frozenset[str]) -> dict:
    # Validate again even for copied models. Reject the whole run before tracking.
    exp = phase15.Experiment.model_validate(exp.model_dump())
    if len({p.audio_sha256 for p in exp.pairs}) != len(exp.pairs):
        raise ValueError("duplicate_recording")
    if set(observations) != {p.sample_id for p in exp.pairs}:
        raise ValueError("metadata_mismatch")
    for pair in exp.pairs:
        obs = observations[pair.sample_id]
        if pair.speaker_id in withdrawn or not (obs.storage and obs.evaluation):
            raise PermissionError("ineligible_run")
    tracked = phase15.track(exp)
    config = {"version": "19a.1", "experiment": tracked["report"]["config_sha256"],
              "observations": {k: v.model_dump() for k, v in observations.items()},
              "source": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    tracked["analysis_sha256"] = phase15.jobs._hash(config)
    tracked["analysis_config"] = config
    for split, result in tracked["report"]["results"].items():
        pairs = [p for p in exp.pairs if p.split == split]
        paired = [p for p in pairs if "failure" not in (p.baseline.status, p.candidate.status)]
        result["both_scored"] = {"n": len(paired), "comparison": phase15.compare(paired) if paired else None}
        result["detail"] = {arm: details(pairs, observations, arm) for arm in ("baseline", "candidate")}
        for key in ("speaker", "characteristic"):
            groups = defaultdict(list)
            for p in pairs:
                groups[p.speaker_id if key == "speaker" else observations[p.sample_id].characteristic].append(p)
            result[key] = {k: phase15.compare(v) for k, v in sorted(groups.items())}
    return tracked


def rehearsal() -> dict:
    exp = phase15.fixture(19)
    meta = {p.sample_id: Observation(storage=True, evaluation=True, baseline_probability=0.8)
            for p in exp.pairs}
    private = analyze(exp, meta, frozenset())
    # Only fixed fixture summaries leave memory. Suppress entire small splits,
    # including complementary cells. Never export model records or identifiers.
    summary = {}
    for split, result in private["report"]["results"].items():
        speakers = {p.speaker_id for p in exp.pairs if p.split == split}
        summary[split] = result["overall"] if len(speakers) >= 5 else "suppressed"
    return {"engineering_only": True, "analysis_sha256": private["analysis_sha256"],
            "resources": private["resources"], "results": summary}


if __name__ == "__main__":
    print(json.dumps(rehearsal(), sort_keys=True))
