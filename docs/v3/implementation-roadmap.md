# Dependency-aware implementation roadmap

Scope: phases 0–20 in [master specification](master-prompt.md). `M` = mandatory release requirement; `R` = experimental or access-gated research; `O` = optional enhancement. A phase is not complete because its title appears in historical docs. Follow [status](implementation-status.md) and the dedicated phase document for implementation findings. This is a dependency graph, not a commitment to start unrelated work.

## Sequence and gates

```mermaid
flowchart LR
  P0[0 Audit] --> P1[1 Foundation]
  P1 --> P2[2 Audio] --> P3[3 Data research] --> P4[4 ASR] --> P5[5 Adaptation]
  P1 --> P6[6 Semantic safety]
  P4 --> P6
  P1 --> P14[14 Security]
  P6 --> P7[7 Streaming] --> P13[13 Scale]
  P4 --> P8[8 Languages]
  P6 --> P9[9 TTS]
  P6 --> P10[10 Accessibility] --> P11[11 Offline]
  P10 --> P12[12 Boards and partner]
  P5 --> P15[15 MLOps]
  P13 --> P16[16 Observability]
  P14 --> P17[17 QA]
  P16 --> P17 --> P18[18 CI and staging] --> P19[19 User pilot] --> P20[20 Release]
```

Safety and privacy checks are continuous; do not postpone a discovered critical issue until Phase 14. Phase 3 data access and Phase 5 acoustic adaptation may remain `BLOCKED` while safe base communication progresses. Phase 7 streaming depends on verified provider capability or a truthful final-only path. Phase 19 needs real voluntary participants; no proxy data may be relabelled. Phase 18 production deployment and paid resources require authorization.

| Phase | Class / priority | Prerequisites and dependencies | Existing components to reuse | Key delivery and test gate | Plan |
|---|---|---|---|---|---|
| 0 Audit | M / critical | Existing repository | All current code/docs/tests | Reproducible baseline, prioritized findings, documented blockers | [0](phases/phase-00-audit.md) |
| 1 Foundation | M / high | 0 | FastAPI modules, config, Alembic | Typed boundaries, errors, transactions, migration compatibility | [1](phases/phase-01-foundation.md) |
| 2 Audio | M / high | 0–1 | Recorder, audio_service, audio_intelligence, derivatives | Safe validation, atypical pause protection, original/derivative comparison | [2](phases/phase-02-audio.md) |
| 3 Data | M/R / high | 0, 2; dataset permission | Existing evaluation harness, FLEURS clips | Licensed registry, splits/leak checks, per-speaker metrics | [3](phases/phase-03-data.md) |
| 4 ASR | M/R / high | 2–3 evidence | ASRProvider, orchestration, Meta, Whisper | Measured routing, source labels, bounded outage behavior | [4](phases/phase-04-asr.md) |
| 5 Adaptation | M/R / high | 3–4, consent, held-out data | Vocab, corrections, calibration schema | Optional calibration; train only if feasible; gated model promotion | [5](phases/phase-05-adaptation.md) |
| 6 Safety | M / critical | 0–1, 4 evidence as available | Guards, candidates, clarification, confirmation gate | Meaning/entity and injection regression suite, immutable provenance | [6](phases/phase-06-safety.md) |
| 7 Streaming | M / medium | 1, 4, 6; provider streaming proof | Recorder, ASR providers, session API | State machine, reconnect/dedupe, real mic and latency measures | [7](phases/phase-07-streaming.md) |
| 8 Languages | M / high | 3–4, 6 | language_service, hints, multilingual UI | Separate en/hi/hinglish measures and critical-entity retention | [8](phases/phase-08-languages.md) |
| 9 Speech | M/O / high | 6, 8; voice-owner consent for banking | tts_service, browser speech, gate | Confirmed-only speech, truthful fallback, stop and locale checks | [9](phases/phase-09-speech.md) |
| 10 Accessibility | M / critical | 0, 6, 9 | Workshop, board, design tokens | Keyboard/screen-reader/mobile checks toward WCAG 2.2 AA | [10](phases/phase-10-accessibility.md) |
| 11 Offline | M/R / medium | 10, 14 | Board, saved phrases, browser TTS | Authorized local data, offline basic use, safe sync/logout | [11](phases/phase-11-offline.md) |
| 12 Partner | M/O / medium | 10, 11, 14 | Cards and tap-to-speak | No-ASR communication, confirmed-only revocable partner sharing | [12](phases/phase-12-partner.md) |
| 13 Backend scale | M where measured / medium | 1, 7, 14, load evidence | FastAPI, Postgres, Compose | Durable jobs, replica consistency, private storage, load report | [13](phases/phase-13-backend.md) |
| 14 Security | M / critical | 0; continuous | Auth, ownership queries, privacy API | Threat model, critical remediation, consent and deletion tests | [14](phases/phase-14-security.md) |
| 15 MLOps | M if models trained / medium | 3–5, 13 | Bench harness, model files | Reproducible versions, promotion/rollback and isolation | [15](phases/phase-15-mlops.md) |
| 16 SRE | M / high | 1, 7, 13 | Trace IDs, healthz, logs | Privacy-safe metrics, readiness, runbooks, measured SLO | [16](phases/phase-16-sre.md) |
| 17 QA | M / critical | Critical paths from all prior phases | Pytest/Vitest, scripts | E2E, AI, accessibility, security and load evidence | [17](phases/phase-17-qa.md) |
| 18 CI/staging | M / high | 13–17 | Docker, backup scripts | Green pipeline, staging smoke, migration/restore/rollback | [18](phases/phase-18-cicd.md) |
| 19 Pilot | M for usefulness claims / high | 10, 14, 17–18; participants | Study harness, existing measures | Consented observations, task outcomes, transparent limits | [19](phases/phase-19-pilot.md) |
| 20 Release | M / medium | 17–19 evidence | README/docs/demo | Truthful release and interview artifacts | [20](phases/phase-20-release.md) |

## Work package contract for every phase

Each linked phase file specifies objective, tasks/subtasks, recommended technology, deliverables, risk, external blockers, security/accessibility checks, and acceptance. Before coding, verify provider/library/license claims against official sources and record an ADR for major changes. Each change needs focused tests and an appropriate full regression gate; distinguish mocks from real integrations. Track actual changed files, migration, tests, measured results, and limitations in the phase file and status tracker. The [testing strategy](testing-strategy.md), [security threat model](security-threat-model.md), [AI research plan](ai-research-plan.md), and [deployment strategy](deployment-strategy.md) add cross-phase criteria without changing phase scope.
