# Environment configuration

| Scope | Settings and authority |
|---|---|
| Development | APP_ENV=development, private local SQLite, explicit local CORS, loopback servers. Development cookie and fallback behavior are local only. |
| Test | APP_ENV=test, generated database and storage directory, no external keys. pytest replaces its suite DB. Run serially in a disposable tree. Browser fixtures run separately under development mode. |
| Local staging | Production API validation with https://127.0.0.1:18443. scripts.stage generates SV13_PASSWORD, SV13_SECRET and SV_OPS_KEY per project. The worker receives only local settings and the read-only verified artifact. |
| Production | [Incomplete template](../../infrastructure/stage/production.env.example). Require separate managed DB credentials, JWT and ops keys, approved HTTPS origin, exact hosts and private mount. Keep values out of source, images and build args. No production secrets were created. |

NEXT_PUBLIC_API_URL is public and fixed at build time. Rebuild for another origin. The isolated proxy alone is trusted for X-Forwarded-Proto and client addresses. In production, HTTPS and WSS are required on communication routes. Browser auth uses __Host-sv, HttpOnly, Secure, Strict and a matching session marker. No operator secret means diagnostics are denied. Validation rejects default/weak JWT values, missing or short DB passwords, identical credentials, relative or traversal storage, debug mode and unsafe origins. Validation cannot verify entropy, volume ACLs or DNS ownership. Use random independent secrets and verify the mount and daemon access separately.

No third-party keys, research restoration, cloud personalization, training or new sharing are enabled. Storage, training, history and external processing permissions remain independent. Do not reuse a test consent decision outside its fixture. Production role separation, provider review, authorized secret rotation and network policy remain 18B requirements.
