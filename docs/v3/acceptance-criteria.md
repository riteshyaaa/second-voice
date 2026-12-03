# Acceptance criteria and release gates

Criteria below are required evidence, not implementation status. Phase-specific details are in [master specification](master-prompt.md) and [phase plans](phases/). Check each against dated results in [status](implementation-status.md).

## Hard safety and privacy gates

- No unconfirmed AI text reaches **server or browser** speech. Direct API and browser edit-after-confirm tests must show zero unauthorized events.
- Original audio/transcript survive until authorized retention expires and are never overwritten by reconstruction. Consent governs storage, third-party processing, training, and future voice banking separately.
- Account export/deletion covers all applicable rows, files, caches and model artifacts; residuals and backup limits are documented and tested. Cross-user access fails for every resource.
- Provider failures and research/mocks are clearly labelled. No clinical or atypical-speech accuracy claim without target-population evidence. Critical security findings are closed before public release.

## Measured initial targets

| Target | Evidence required | Current status |
|---|---|---|
| Better ASR through personalization where effective | Held-out, speaker-disjoint baseline vs candidate with regressions reported | Not measured |
| First partial <1 s; short final <3 s | Real microphone/provider, stated hardware/network and p50/p95, no excluded failures | Not measured; existing batch historical latencies >3 s |
| 50 concurrent streaming sessions | Repeatable load scenario, error rate, p50/p95/p99 and resources | Not implemented/measured |
| Critical-module coverage >=90% | Defined critical module set and coverage report | Not measured; test counts are not coverage |
| WCAG 2.2 AA | Automated checks plus manual keyboard/screen-reader/motor review | Not assessed |
| Pilot 99.9% availability objective | Defined SLO window/monitoring and observed uptime | No pilot measurement |
| Recovery and rollback | Tested restore, migration rollback and incident runbook | Historical restore only; fresh v3 check pending |
| Reproducible AI evaluation | Licensed manifest, versioned model/data, splits, metrics and raw report | Typical-speech archived results only |

If a target fails, report actual result and bottleneck. Never manipulate data or benchmark scope to pass a target. No production release with unresolved critical safety/security failure or incomplete consent/deletion behavior.
