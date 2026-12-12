# Phase 15 — MLOps/lifecycle

**Priority/class:** M if models trained / medium. **Prerequisites/dependencies:** 3–5, 13. **Status:** IN PROGRESS under [ADR 0022](../decisions/0022-phase15-engineering.md).

## Objective and technical requirements

Evaluate MLflow/equivalent. Version datasets/models/configs/experiments/evaluations/artifacts; track reproducible training, registry, promotion criteria, rollback, provider versions, degradation. Separate baseline/candidate/production states. Test regressions and rollback; isolate speaker models. Evaluate ONNX/quantization only when measured useful. Track accuracy, latency, CPU/GPU/memory, load/throughput and cost per successful session. Never retrain on unconfirmed interaction or silently deploy behavior-changing models.

## Existing components to reuse

Bench harness, model files.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Reproducible versions, promotion/rollback and isolation. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings

### 15A | Offline engineering, 2026-12-12

Use the verified Phase 3 infrastructure, 4A baseline, 5B controls and tested distributed 13/14 subset. Require deterministic synthetic replay, associated version and environment, owner and consent verification, rejection of unsafe promotion, integrity checks, fallback rehearsal and non-destructive interruption inventory. [Results](../phase15-results.md) and [runbook](../phase15-runbook.md). No schema or communication changes.

### 15B | Empirical and production lifecycle, blocked

Keep every original requirement above and in the master specification. Require full 3 through 5 and 13, applicable security review, independent authorized validation and separate final veto, reproducible real training, measured degradation and operational costs, approved rollout and live rollback proof. No retraining on unconfirmed interactions. No approval through offline tooling.
