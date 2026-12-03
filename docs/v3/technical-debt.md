# Prioritized technical debt

See [audit](repository-audit.md) for evidence and severity. This register is a handoff, not authorization to start Phase 1.

| Priority | Debt | Owner phase | Completion evidence |
|---|---|---|---|
| Critical, partially remediated | Browser fallback used mutable edit text after confirmation | 0 safety triage / 6 | Server-confirmed text response and focused tests now pass; real browser edit-after-confirm regression remains |
| Critical | Audio persists with false storage-consent flag | 0 privacy triage / 14 | Explicit consent contract, tested retention/deletion behavior |
| High | Account wipe leaves user and possibly residual dependent data | 14 | Residual DB/file/backup policy tests and revoked login/token |
| High | Misleading calibration, adaptation, retention and landing claims | 10, 14, 20 | UI matches verified behavior and consent flow |
| High | Insecure production defaults and long-lived localStorage token | 14, 18 | Fail-closed production config, session strategy and security checks |
| High | Body/format validation trusts MIME and reads before limit | 2, 14 | Content validation, request bounds, malformed/oversized tests |
| High | `npm audit` reports critical Next and high PostCSS package entries | 14, 18 | Advisory applicability review and compatible tested upgrade |
| Medium | Language list exceeds measured support | 8 | Per-language evaluation and transparent unsupported response |
| Medium | Single-process rate limits; no durable jobs/metrics | 13, 16 | Multi-replica/load and restart evidence |
| Medium | Dated CLARIS vocoder availability assertion | 3, 4 | Current official checkpoint/license/compatibility review |
| Low | Historical test counts and schema diagram drift | 0, 20 | Dated v3 links and updated public summary |

Sequence: triage the two critical safety/privacy findings before adding dependent capabilities, then address account control and hostile uploads. No debt item is `VERIFIED` by a passing unrelated suite.
