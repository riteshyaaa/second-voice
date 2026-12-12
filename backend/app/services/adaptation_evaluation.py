"""Phase 5B promotion decisions; synthetic fixtures can test logic but never authorize activation."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EvaluationEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["trusted_real", "synthetic_test"]
    status: Literal["completed", "failed"]
    baseline_model: str = Field(min_length=1)
    candidate_model_id: int = Field(gt=0)
    candidate_artifact_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    dataset_revision: str = Field(pattern=r"^[0-9a-f]{64}$")
    validation_split_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    final_split_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    metric_provenance: str = Field(min_length=1)
    baseline_validation_wer: float = Field(ge=0)
    candidate_validation_wer: float = Field(ge=0)
    baseline_final_wer: float = Field(ge=0)
    candidate_final_wer: float = Field(ge=0)
    validation_failures: int = Field(ge=0)
    final_failures: int = Field(ge=0)


class PromotionPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    maximum_validation_wer_regression: float = Field(default=0, ge=0)
    maximum_final_wer_regression: float = Field(default=0, ge=0)
    maximum_failures: int = Field(default=0, ge=0)
    # Engineering defaults are conservative controls, not scientific thresholds.


def promotion_decision(*, evidence: EvaluationEvidence | None, policy: PromotionPolicy,
                       model_id: int, artifact_sha256: str, dataset_revision: str,
                       artifact_class: str, consent_valid: bool) -> dict:
    def reject(reason: str) -> dict:
        return {"eligible": False, "reason": reason, "decision_mode": "engineering_gate"}

    if not consent_valid:
        return reject("consent_revoked")
    if artifact_class != "real_candidate":
        return reject("artifact_not_real_candidate")
    if evidence is None or evidence.status != "completed":
        return reject("evaluation_missing_or_failed")
    if evidence.mode != "trusted_real":
        return reject("synthetic_evidence")
    if (evidence.candidate_model_id != model_id or
            evidence.candidate_artifact_sha256 != artifact_sha256 or
            evidence.dataset_revision != dataset_revision):
        return reject("artifact_or_dataset_revision_mismatch")
    if evidence.validation_split_sha256 == evidence.final_split_sha256:
        return reject("evaluation_split_overlap")
    if evidence.validation_failures > policy.maximum_failures or evidence.final_failures > policy.maximum_failures:
        return reject("evaluation_failures")
    if evidence.candidate_validation_wer > evidence.baseline_validation_wer + policy.maximum_validation_wer_regression:
        return reject("validation_regression")
    if evidence.candidate_final_wer > evidence.baseline_final_wer + policy.maximum_final_wer_regression:
        return reject("final_test_veto")
    return {"eligible": True, "reason": "policy_satisfied", "decision_mode": "engineering_gate"}


def record_test_evaluation(db, *, user_id: int, model_id: int,
                           evidence: EvaluationEvidence, policy: PromotionPolicy) -> dict:
    """Persist a labelled synthetic gate exercise; never change model eligibility.

    This internal function is deliberately not exposed as a user metrics API.
    A future trusted real evaluator requires a separate Phase 5C entry point.
    """
    from .. import models
    from .adaptation import _fail, verify_artifact

    model = db.query(models.AdaptationModel).filter_by(id=model_id, user_id=user_id).first()
    if model is None:
        _fail("MODEL_UNAVAILABLE", 404)
    if model.status != "test_only" or model.format != "synthetic_json" or not verify_artifact(model):
        _fail("TEST_MODEL_UNAVAILABLE")
    if evidence.mode != "synthetic_test":
        _fail("UNTRUSTED_EVALUATION_MODE")
    decision = promotion_decision(evidence=evidence, policy=policy, model_id=model.id,
        artifact_sha256=model.checksum, dataset_revision=model.dataset_revision,
        artifact_class="test_only", consent_valid=True)
    model.evaluation = {"schema_version": 1, "execution_mode": "synthetic_test",
        "status": evidence.status, "baseline_model": evidence.baseline_model,
        "candidate_model_id": evidence.candidate_model_id,
        "dataset_revision": evidence.dataset_revision,
        "validation_split_sha256": evidence.validation_split_sha256,
        "final_split_sha256": evidence.final_split_sha256,
        "metric_provenance": evidence.metric_provenance,
        "failure_accounting": {"validation": evidence.validation_failures, "final": evidence.final_failures},
        "promotion_decision": decision,
        "warning": "Synthetic fixture; no acoustic evaluation or effectiveness evidence"}
    db.commit()
    return decision
