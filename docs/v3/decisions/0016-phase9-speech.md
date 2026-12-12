# ADR 0016 — Confirmed speech engineering

Accepted 2026-12-12 under owner authorization. Only independent Phase 9 engineering may use tested Phase 6 confirmation and Phase 8 routing before empirical verification. Preserve every Phase 6–9 requirement, ADR 0013 (Phase 13 distributed implementation and Phase 17 verification of 50 sessions), Gates B/C and the Phase 10 boundary.

Use explicit local browser voices by default, one consented configured batch adapter on request and manual retry only. Keep audio request-scoped. Reject unvalidated formats and unsupported markup. Prefer measured installed voices before taking on model or license risk. Bind confirmation to immutable content and recheck after synthesis. Require fresh confirmation for legacy unbound events. See the Phase 9 results for acceptance and migration.

## Security and compatibility

The access-token parser previously accepted purpose-scoped stream tickets and identified accounts by reusable numeric IDs alone. This could authorize speech after account replacement. Require an access purpose and an account tag derived via domain-separated HMAC over the salted password hash. Check account tags on stream tickets too. This invalidates existing tokens and requires login again. No password hash is included in a token.

Require reviewed confirmation binding even when that prevents replay of older records. Replace tone previews with fixed JSON and retire retained-file playback. ElevenLabs is disabled pending format and voice validation. The [API migration](../../api.md) and [provider matrix](../tts-capabilities.md) describe alternatives.
