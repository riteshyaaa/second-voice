# Second Voice 3.0 documentation

**2026-12-13 · Phase 20A.** [Internal engineering preview](preview/README.md) · [Setup](preview/setup.md) · [Outstanding acceptance](preview/next.md).

**2026-12-13 | Phase 19A.** [Engineering results and review materials](phase19-results.md). [19B remains blocked](phase19b-checklist.md).

Phase 11 · [Offline capabilities, storage and evidence](phase11-results.md) · [Installation, recovery and device checks](phase11-manual.md) · [Scope](decisions/0018-phase11-offline.md)

This directory is the persistent engineering framework. Historical `docs/` files remain evidence of earlier work; they are not automatically current. Code and fresh checks decide current status.

## Reading order

1. [Product vision](product-vision.md), [current architecture](current-architecture.md), and [system design](system-design.md): purpose and observed structure.
2. [Implementation status](implementation-status.md): verified progress, next action, and blockers.
3. [Roadmap](implementation-roadmap.md) and the applicable [phase plan](phases/): requirements, dependencies, and acceptance checks.
4. [Acceptance criteria](acceptance-criteria.md): release gates and measurable targets.
5. [Repository audit](repository-audit.md), [technical debt](technical-debt.md), and [baseline evaluation](baseline-evaluation.md): Phase 0 evidence.
6. [Master prompt](master-prompt.md): the complete original three-part user specification, preserved verbatim.
7. [Decisions](decisions/) and [build log](build-log.md): rationale and dated changes.

Supporting plans: [AI research](ai-research-plan.md), [security threat model](security-threat-model.md), [testing](testing-strategy.md), and [deployment](deployment-strategy.md). The `phases/` directory contains one living implementation document for each phase, 0–20.

## Evidence vocabulary

`VERIFIED` means the named acceptance criteria were observed in the stated environment. `IMPLEMENTED` means code exists but required validation remains. `BLOCKED` names an external condition. Historical measurements remain dated and are not current guarantees. A plan or a passing mock is never evidence of real user effectiveness.

Under accepted [ADR 0003](decisions/0003-readiness-gates-proposal.md), `VERIFIED FOR ENGINEERING DEVELOPMENT` means **Gate A only** and permits Phase 1 engineering. Gate B AI effectiveness and Gate C public-release criteria retain their own mandatory evidence. Read the [status tracker](implementation-status.md) for current gate results.
