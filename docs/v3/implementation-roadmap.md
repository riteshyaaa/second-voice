# Dependency-aware implementation roadmap

**2026-12-13 · Phase 20A.** [ADR 0027](decisions/0027-internal-preview.md) allows internal documentation and synthetic demonstration after Gate A using 17, 18A and 19A evidence. The full release row and every original criterion still apply.

**2026-12-13 | Phase 19A.** [ADR 0026](decisions/0026-phase19-preparation-proposal.md) permits independent internal preparation only. [19A results](phase19-results.md) do not satisfy 19B dependencies.

**2026-12-13 | [ADR 0025 accepted](decisions/0025-phase18-local-entry-proposal.md).** 18A permits local CI and synthetic staging engineering on tested subsets. 18B external verification remains blocked. Full 13-17 prerequisites and original acceptance remain mandatory.

**2026-12-13 | Phase 17 in progress.** [ADR 0024](decisions/0024-phase17-engineering.md) permits scoped QA on available critical paths. Full dependencies and Phase 18 entry remain unchanged. [Evidence](phase17-results.md).

**2026-12-12 | Phase 13 update.** ADR 0021 permits Phase 13 engineering after local 14 regression. Finish distributed fault and Linux worker verification before accepting either phase. Phase 17 retains all 50-session verification. 12B stays blocked. [ADR 0022](decisions/0022-phase15-engineering.md) permits only offline 15A on the verified subsets. [Evidence and reproduction](phase13-results.md).

2026-12-12 ? [ADR 0020](decisions/0020-phase14-security.md) moves Phase 14 engineering before 13 and 12B. [Local evidence](phase14-results.md) leaves both follow-on phases blocked. No release criteria changed.

2026-12-12 · [ADR 0018](decisions/0018-phase11-offline.md) permits independently tested Phase 11 public writing with continuous security checks before remaining Phase 10 and 14 work. Both prerequisites remain for full acceptance. Phase 12 retains 10, 11 and 14. ADR 0013 still assigns distributed work to Phase 13 and verification of 50 concurrent sessions to Phase 17.

Scope: phases 0–20 in [master specification](master-prompt.md). `M` = mandatory release requirement; `R` = experimental or access-gated research; `O` = optional enhancement. A phase is not complete because its title appears in historical docs. Follow [status](implementation-status.md) and the dedicated phase document for implementation findings. This is a dependency graph, not a commitment to start unrelated work.

## Sequence and gates

```mermaid
flowchart LR
  P0[0 Audit] -->|Gate A| P1[1 Foundation]
  P1 --> P2[2 Audio] --> P3[3 Data research] --> P4[4 ASR]
  P4 --> P4A[4A Engineering] --> P5A[5A Contextual]
  P4A --> P5B[5B Infrastructure]
  P3 --> E[Authorized target data and separate validation/final evaluation]
  P4 --> P4B[4B Effectiveness] --> P5C[5C Acoustic adaptation]
  E --> P5C
  P5A --> P5C
  P5B --> P5C
  P1 --> P6A[6A Semantic engineering]
  P4 --> P6A
  P6A --> P7A[7A Streaming engineering] --> P7B[7B Target-speaker streaming]
  P6A --> P6B[6B Semantic effectiveness] --> P7B
  E --> P6B
  E --> P7B
  P7A --> P13[13 Scale and distributed streaming]
  P6A --> P6[6 Semantic safety]
  P1 --> P14[14 Security]
  P4 --> P8[8 Languages]
  P6 --> P8
  P7A -. verified engineering subset .-> P8
  P6 --> P9[9 TTS]
  P6 --> P10[10 Accessibility] --> P11[11 Offline]
  P10 --> P12[12 Boards and partner]
  P5B --> P15A[15A Offline lifecycle]
  P13 -. tested subset .-> P15A
  P14 -. tested controls .-> P15A
  P15A --> P15[15B Empirical and production lifecycle]
  P13 --> P15
  P5C --> P15
  P13 --> P16[16 Observability]
  P14 --> P17[17 QA]
  P13 --> P17
  P15A --> PREP[19A Internal preparation] --> P19
  P16 --> P17[17 QA and 50-session verification] --> P18[18 CI and staging] --> P19[19B User pilot] -->|Gate C before public deployment| P20[20 Release]
```

Safety and privacy checks are continuous; do not postpone a discovered critical issue until Phase 14. Phase 3 data access and Phase 5 acoustic adaptation may remain `BLOCKED` while safe base communication progresses. Phase 7 streaming depends on verified provider capability or a truthful final-only path. Phase 19 needs real voluntary participants; no proxy data may be relabelled. Phase 18 production deployment and paid resources require authorization.

**Accepted owner decision, 2026-12-06:** [ADR 0011](decisions/0011-phase7-engineering-dependency-proposal.md) splits Phase 6A/6B and Phase 7A/7B for scheduling. Verified Phase 6A permits Phase 7A engineering. Phase 7B depends on Phase 6B and authorized target-speaker evidence. Every original Phase 6 and Phase 7 empirical criterion remains mandatory. Gate B and Gate C are unverified; Phase 5C remains blocked.

**Phase 7A runtime checkpoint, 2026-12-06:** The Windows CTranslate2 signing-policy block was isolated; Docker Linux CPU INT8 completed actual incremental/final recognition and authenticated fixture-based browser review and confirmed speech. Physical-microphone latency, extended-pause behavior, cancellation timing and audible speech remain owner-assisted outstanding requirements. The original 50-session target and live latency targets remain unmet or unverified, so Phase 7A stays IN PROGRESS. See [measured results](phase7a-runtime-results.md) and [local Docker instructions](phase7a-local-docker.md).

**Accepted owner decision, 2026-12-06:** [ADR 0013](decisions/0013-phase7-capacity-verification-proposal.md) assigns distributed streaming coordination/scalability implementation to Phase 13 and verification of the **unchanged** 50-concurrent-streaming-session requirement to Phase 17. Its load mix, latency thresholds, reliability and security requirements remain mandatory. No capacity criterion is satisfied by this reassignment; Gate C remains blocked until all applicable original criteria pass.

**Accepted owner decision, 2026-12-06:** [ADR 0014](decisions/0014-phase8-engineering-entry.md) allows the independently testable Phase 8 engineering subset to reuse verified Phase 7 engineering components while Phase 7A retains its outstanding empirical requirements. Phase 8 engineering does not imply language effectiveness or Gate B evidence.

## Adopted readiness gates (ADR 0003)

The **Phase 0 → Phase 1 edge is Gate A: engineering development readiness**, not completion of every later-phase audit observation. Phase 0 may be `VERIFIED FOR ENGINEERING DEVELOPMENT` while Gate B and Gate C remain open. Gate A requires corrected active-storage privacy, confirmed-only speech in direct API and browser checks, usable core/failure workflows in available environments, reproducible dependencies, safe fresh and supported PostgreSQL migration, triaged dependency risk, and honest limitations. A new critical safety or privacy defect closes Gate A until corrected.

**Gate B: AI effectiveness readiness** is required before any atypical-speech, personalization, meaning-preservation or multilingual effectiveness claim. Its implementation owners are Phases 3 (licensed target data and speaker splits), 4 (ASR), 5 (personalization), 6 (semantic safety), 8 (languages), and 17/19 (independent evaluation and real users). **Gate C: public production release readiness** requires Phases 7/9 (real provider/device speech and cancellation), 10/12 (comprehensive accessibility and alternatives), 13/14 (storage, privacy and security), 16–18 (monitoring, backup/restore, rollback, CI/staging and reliability), 19 (real-user evaluation), and 20 (truthful release). Gate C also requires no unacceptable unresolved security/privacy risk. All original phase acceptance checks and measured targets remain mandatory at their assigned phase and claim/release gate; see [criteria](acceptance-criteria.md).

The changed prerequisites and reasons are recorded in [ADR 0003](decisions/0003-readiness-gates-proposal.md). Later placement avoids requiring work that depends on Phase 1 before Phase 1 can begin; it does not waive any criterion or authorize public deployment.

For Phase 4, the owner approved [ADR 0007](decisions/0007-phase4-asr-provider-routing-and-evidence.md): **4A** can verify provider engineering and a real typical-speech local baseline after Phase 2 audio and Phase 3 infrastructure under Gate A; **4B** retains the original measured routing, atypical/multilingual model comparison and held-out uncertainty calibration requirements. 4B depends on lawful target-speaker access and appropriate splits, and remains a Gate B requirement. Phase 5 adaptation remains separate and cannot infer effectiveness from 4A.

**Accepted 2026-12-06:** The owner approved [ADR 0008](decisions/0008-phase5-personalization-milestones-proposal.md). 5A calibration/contextual engineering and 5B adaptation infrastructure are independently permitted after Gate A, Phases 1-2, Phase 3 infrastructure and 4A, subject to applicable consent/privacy/security verification. 5A is verified and 5B infrastructure is implemented with explicitly labelled synthetic execution under [ADR 0009](decisions/0009-phase5b-test-lifecycle.md). 5C retains original Phases 3-4 evidence, authorized target recordings, a verified trainable checkpoint, appropriate compute and separate validation/final evaluation datasets. Acoustic activation without required evaluation remains prohibited; Gates B/C remain unverified.

| Phase | Class / priority | Prerequisites and dependencies | Existing components to reuse | Key delivery and test gate | Plan |
|---|---|---|---|---|---|
| 0 Audit | M / critical | Existing repository | All current code/docs/tests | Gate A engineering baseline; track Gate B/C findings without declaring them passed | [0](phases/phase-00-audit.md) |
| 1 Foundation | M / high | Phase 0 Gate A | FastAPI modules, config, Alembic | Typed boundaries, errors, transactions, migration compatibility | [1](phases/phase-01-foundation.md) |
| 2 Audio | M / high | Gate A, 1 | Recorder, audio_service, audio_intelligence, derivatives | Safe validation, atypical pause protection, original/derivative comparison | [2](phases/phase-02-audio.md) |
| 3 Data | M/R / high | Gate A, 2; dataset permission | Existing evaluation harness, FLEURS clips | Licensed registry, splits/leak checks, per-speaker metrics for Gate B | [3](phases/phase-03-data.md) |
| 4 ASR | M/R / high | 2–3 evidence | ASRProvider, orchestration, Meta, Whisper | Measured routing, source labels, bounded outage behavior | [4](phases/phase-04-asr.md) |
| 5 Adaptation | M/R / high | 3–4, consent, held-out data | Vocab, corrections, calibration schema | Optional calibration; train only if feasible; gated model promotion | [5](phases/phase-05-adaptation.md) |
| 6 Safety | M / critical | Gate A, 1, 4 evidence as available | Guards, candidates, clarification, confirmation gate | Meaning/entity and injection regression suite, immutable provenance; Gate B claim evidence | [6](phases/phase-06-safety.md) |
| 7 Streaming | M / medium | 7A: verified 6A, 1/4 engineering; 7B: 6B and target evidence | Recorder, ASR providers, session API | 7A transport/state/limits; 7B original target-speaker real mic and latency measures | [7](phases/phase-07-streaming.md) |
| 8 Languages | M / high | 3–4, 6; independently testable engineering may reuse verified 7A transport/privacy/confirmation subset (ADR 0014) | language_service, hints, multilingual UI | Explicit en/hi/hinglish selection and routing engineering; separate language measures and critical-entity retention remain Gate B evidence | [8](phases/phase-08-languages.md) |
| 9 Speech | M/O / high | 6, 8; voice-owner consent for banking | tts_service, browser speech, gate | Confirmed-only speech, truthful fallback, stop and locale checks | [9](phases/phase-09-speech.md) |
| 10 Accessibility | M / critical | Gate A, 6, 9 | Workshop, board, design tokens | Keyboard/screen-reader/mobile checks toward WCAG 2.2 AA for Gate C | [10](phases/phase-10-accessibility.md) |
| 11 Offline | M/R / medium | 10, 14 | Board, saved phrases, browser TTS | Authorized local data, offline basic use, safe sync/logout | [11](phases/phase-11-offline.md) |
| 12 Partner | M/O / medium | 10, 11, 14 | Cards and tap-to-speak | No-ASR communication, confirmed-only revocable partner sharing | [12](phases/phase-12-partner.md) |
| 13 Backend scale | M / medium | 1, 7A functional streaming, 14 | FastAPI, Postgres, Compose | Distributed session coordination, global limits/replay/cancellation, horizontal scaling, durable jobs, replica consistency, private storage | [13](phases/phase-13-backend.md) |
| 14 Security | M / critical | Gate A; continuous | Auth, ownership queries, privacy API | Threat model, critical remediation, consent and deletion tests for Gate C | [14](phases/phase-14-security.md) |
| 15 MLOps | M if models trained / medium | 15A per ADR 0022, 15B retains 3 through 5 and 13 | Bench harness, model files | Reproducible versions, promotion/rollback and isolation | [15](phases/phase-15-mlops.md) |
| 16 SRE | M / high | 1, 7, 13 | Trace IDs, healthz, logs | Privacy-safe metrics, readiness, runbooks, measured SLO | [16](phases/phase-16-sre.md) |
| 17 QA | M / critical | Critical paths from all prior phases; Phase 13 distributed streaming controls for capacity test | Pytest/Vitest, scripts | E2E, AI, accessibility, security and unchanged 50-session capacity/load verification | [17](phases/phase-17-qa.md) |
| 18 CI/staging (18A local, 18B external) | M / high | 13–17 | Docker, backup scripts | Green pipeline, staging smoke, migration/restore/rollback | [18](phases/phase-18-cicd.md) |
| 19A Internal preparation | Engineering only | ADR 0026, existing fixture tools | Phases 3, 4 and 15 | [Rehearsal and review drafts](phase19-results.md) | No empirical acceptance |
| 19B Pilot | M for usefulness claims / high | 10, 14, 17–18; participants | Study harness, existing measures | Consented observations, task outcomes, transparent limits | [19](phases/phase-19-pilot.md) |
| 20 Release | M / medium | 17–19 evidence; Gate C before public deployment | README/docs/demo | Truthful release and interview artifacts | [20](phases/phase-20-release.md) |

## Work package contract for every phase

Each linked phase file specifies objective, tasks/subtasks, recommended technology, deliverables, risk, external blockers, security/accessibility checks, and acceptance. Before coding, verify provider/library/license claims against official sources and record an ADR for major changes. Each change needs focused tests and an appropriate full regression gate; distinguish mocks from real integrations. Track actual changed files, migration, tests, measured results, and limitations in the phase file and status tracker. The [testing strategy](testing-strategy.md), [security threat model](security-threat-model.md), [AI research plan](ai-research-plan.md), and [deployment strategy](deployment-strategy.md) add cross-phase criteria without changing phase scope.
## Phase 8 engineering/effectiveness split, 2026-12-06

[ADR 0014](decisions/0014-phase8-engineering-entry.md) permits independently testable Phase 8 language engineering on the verified Phase 7 transport/privacy/confirmation subset. [Phase 8 results](phase8-results.md) record the current implementation and two-clip typical-speech probe. Phase 8 empirical English/Hindi/Hinglish meaning and language requirements remain open under Gate B; this scheduling adjustment does not complete Phase 7A, 7B, 6B or 5C. Phase 13/17 retain the unchanged 50-session capacity requirement under ADR 0013. See ADR 0016 below for the later Phase 9 decision.

## Phase 9 engineering entry · 2026-12-12

[ADR 0016](decisions/0016-phase9-speech.md) authorizes the [independent speech subset](phase9-results.md) on tested Phase 6 and 8 engineering. All earlier and original Phase 9 obligations remain. Phase 10 remains out of scope.

## Phase 10 engineering entry · 2026-12-12

[ADR 0017](decisions/0017-phase10-accessibility.md) supersedes only the earlier hold on independent Phase 10 UI work. Keep the original roadmap table, Gates B and C, empirical obligations and Phase 11 prerequisites unchanged. [Results](phase10-results.md) distinguish browser evidence and open manual work.

## Phase 12A exception · 2026-12-12

[ADR 0019](decisions/0019-phase12a-boards.md) permits the independent board subset only. The original 10, 11 and 14 dependencies still govern full Phase 12. Private sharing requires separate approval. Phase 13 entry remains independent.

## Phase 16A dependency adjustment | 2026-12-12

[ADR 0023](decisions/0023-phase16-observability.md) adds an independent 16A path from Phase 1, functional 7A, focused 13 distributed engineering and 15A offline infrastructure. The original graph and table continue to govern full acceptance. 16B requires representative production and empirical monitoring, including applicable 15B evidence. [Local results](phase16-results.md) grant no Phase 17 or release authorization.
