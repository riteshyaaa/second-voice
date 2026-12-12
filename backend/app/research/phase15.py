"""Offline synthetic experiments. No inference, uploads or private report import."""
from ..core import telemetry
import argparse
import hashlib
import json
import platform
import random
import time
import tracemalloc
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import lifecycle as registry
from . import phase3
from .lifecycle import Record, jobs


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, allow_inf_nan=False)


class Outcome(Strict):
    status: Literal["success", "failure", "abstain"]
    hypothesis: str = Field(default="", max_length=256)
    meaning: Literal["preserved", "changed", "unknown"] = "unknown"
    latency_ms: float = Field(ge=0, le=600000)

    @model_validator(mode="after")
    def consistent(self):
        if self.status != "success" and (self.hypothesis or self.meaning != "unknown"):
            raise ValueError("invalid_nonresponse")
        return self


class Pair(Strict):
    sample_id: str = Field(pattern=r"^[a-z0-9_-]{1,64}$")
    speaker_id: str = Field(pattern=r"^[a-z0-9_-]{1,64}$")
    audio_sha256: str = Field(pattern=registry.SHA)
    split: Literal["train", "validation", "test"]
    language: Literal["en", "hi"]
    reference: str = Field(min_length=1, max_length=256)
    baseline: Outcome
    candidate: Outcome


class Experiment(Strict):
    seed: int = Field(ge=0, le=2**32 - 1)
    pairs: tuple[Pair, ...] = Field(min_length=3, max_length=100)
    version: Literal[1] = 1
    mode: Literal["synthetic_test"] = "synthetic_test"

    @model_validator(mode="after")
    def disjoint(self):
        rows = [p.model_dump() for p in self.pairs]
        if ({p.split for p in self.pairs} != {"train", "validation", "test"}
                or phase3.leakage_errors(rows, protocol="generalization")
                or any(not phase3.normalize_text(p.reference, p.language) for p in self.pairs)):
            raise ValueError("invalid_partition")
        return self


def summarize(pairs: list[Pair], role: str) -> dict:
    rows = []
    labels = dict.fromkeys(("preserved", "changed", "unknown"), 0)
    for pair in pairs:
        out = getattr(pair, role)
        labels[out.meaning] += 1
        rows.append(dict(status="failure" if out.status == "failure" else "success",
            abstained=out.status == "abstain", hypothesis=out.hypothesis,
            metrics=phase3.score(pair.reference, out.hypothesis, pair.language),
            asr_latency_s=out.latency_ms / 1000))
    return {**phase3.aggregate(rows), "synthetic_meaning_labels": labels}


def compare(pairs: list[Pair]) -> dict:
    base, candidate = (summarize(pairs, role) for role in ("baseline", "candidate"))
    delta = {}
    for metric in base["metrics"]:
        a, b = (result["metrics"][metric]["rate"] for result in (base, candidate))
        delta[metric] = None if None in (a, b) else b - a
    for key in ("failed", "abstained"):
        delta[key] = candidate[key] - base[key]
    delta["meaning_changed"] = (candidate["synthetic_meaning_labels"]["changed"]
                                - base["synthetic_meaning_labels"]["changed"])
    return {"baseline": base, "candidate": candidate, "candidate_minus_baseline": delta,
            "alerts": [k for k, v in delta.items() if v is None or v > 0]}


@telemetry.timed("evaluation")
def evaluate(exp: Experiment) -> dict:
    config = exp.model_dump(mode="json")
    dataset = jobs._hash([{k: v for k, v in p.items() if k not in ("baseline", "candidate")}
                          for p in config["pairs"]])
    records = {}
    for role in ("baseline", "candidate"):
        artifact = [p[role] for p in config["pairs"]]
        records[role] = Record(identity=f"fixture-{role}", version=1, kind="synthetic",
            provider="fixture-v1", architecture="scripted outputs", runtime="python",
            sha256=jobs._hash(artifact), provenance="embedded synthetic table",
            languages=tuple(sorted({p.language for p in exp.pairs})), dataset=dataset,
            rights="Engineering only", limitations="No audio or inference").model_dump(mode="json")
    results = {}
    for split in ("validation", "test"):
        pairs = [p for p in exp.pairs if p.split == split]
        results[split] = {"overall": compare(pairs), "languages": {
            lang: compare([p for p in pairs if p.language == lang])
            for lang in sorted({p.language for p in pairs})}}
    return {"mode": exp.mode, "effectiveness_evidence": False, "promotion_allowed": False,
            "config_sha256": jobs._hash(config), "dataset_sha256": dataset, "models": records,
            "scoring": phase3.NORMALIZATION_VERSION, "results": results}


def fixture(seed: int) -> Experiment:
    pairs = []
    for i, split in enumerate(("train", "validation", "test")):
        for j, (lang, ref) in enumerate((("en", "please wait"), ("hi", "कृपया रुकें"))):
            base = Outcome(status="success", hypothesis=ref, meaning="preserved", latency_ms=12)
            candidate = (Outcome(status="failure", latency_ms=25) if i == 1 and j else
                         Outcome(status="abstain", latency_ms=10) if i == 2 and j else
                         Outcome(status="success", hypothesis="go", meaning="changed", latency_ms=9))
            pairs.append(Pair(sample_id=f"s{i}{j}", speaker_id=f"p{i}", split=split,
                audio_sha256=jobs._hash(["placeholder", i, j]), language=lang,
                reference=ref, baseline=base, candidate=candidate))
    random.Random(seed).shuffle(pairs)
    return Experiment(seed=seed, pairs=tuple(pairs))


@telemetry.timed("experiment")
def track(exp: Experiment) -> dict:
    env = {"python": platform.python_version(), "os": platform.system(), "machine": platform.machine(),
           "packages": {k: version(k) for k in ("pydantic", "sqlalchemy", "fastapi")},
           "sources": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in
                       map(Path, (__file__, phase3.__file__, jobs.__file__, registry.__file__))}}
    tracing = tracemalloc.is_tracing()
    if not tracing:
        tracemalloc.start()
    try:
        start, cpu = time.perf_counter(), time.process_time()
        report = evaluate(exp)
        resources = {"scoring_wall_s": time.perf_counter() - start,
                     "scoring_cpu_s": time.process_time() - cpu,
                     "python_peak_bytes": None if tracing else tracemalloc.get_traced_memory()[1]}
    finally:
        if not tracing:
            tracemalloc.stop()
    return {"experiment_sha256": jobs._hash([env, report]), "environment": env,
            "created_utc": datetime.now(timezone.utc).isoformat(), "resources": resources,
            "configuration": exp.model_dump(mode="json"), "report": report}


def main():
    telemetry.service = "offline"
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    run = commands.add_parser("simulate")
    run.add_argument("--seed", type=int, default=7, choices=None)
    run.add_argument("--output", type=Path, required=True)
    commands.add_parser("baseline").add_argument("root", type=Path)
    commands.add_parser("inventory").add_argument("owner", type=int)
    args = parser.parse_args()
    if args.action == "simulate":
        if not 0 <= args.seed < 2**32 or not args.output.is_dir():
            parser.error("invalid seed or output directory")
        result = track(fixture(args.seed))
        digest = jobs._hash(result)
        jobs._write_once(args.output / f"{digest}.json", jobs._canonical(result))
        print(json.dumps({"synthetic_run": digest, "experiment": result["experiment_sha256"],
                          "resources": result["resources"]}))
    elif args.action == "baseline":
        plan = registry.rollback_plan(registry.BASELINE, args.root, registry.TARGET)
        print(json.dumps(plan))
        if not plan["selected"]:
            raise SystemExit(1)
    else:
        with jobs.SessionLocal() as db:
            counts = registry.inventory(db, args.owner)
            print(json.dumps(counts))
            if any(v for k, v in counts.items() if k != "verified"):
                raise SystemExit(1)


if __name__ == "__main__":
    main()
