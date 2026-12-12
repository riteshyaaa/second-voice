# Phase 11 public writing core · 2026-12-12

**IN PROGRESS** under [ADR 0018](decisions/0018-phase11-offline.md). [Installation and owner verification](phase11-manual.md). Evidence applies to the public document and the exercised desktop workflows only.

## Operating modes

| Conditions | Writing and six public choices | Full workspace, identity and inference | Speech and recovery |
|---|---|---|---|
| Internet and reachable frontend/API | Available online, initializes offline | Server validates credentials. Provider configuration, consent, model readiness and successful inference are separate | Exact confirmed content only. Device voice if available or explicitly authorized configured provider |
| No internet, reachable local frontend/API | Available | Auth and local phrasebook can work. Local Whisper requires configured Linux runtime. No claim of offline cloud, reconstruction or general translation | Confirmed local device route possible with server and installed voice. No network voices assumed |
| Browser alone after setup | Cached writing with no account access | No private cards, account validation, ASR, reconstruction, AI or translation | Written presentation only. No audio, queue or automatic retry |
| API unavailable but frontend reachable | Use Write offline from header or /write | Account operations can fail even when browser reports online. Shell does not inspect credentials | Keep draft here. Retry health or explicitly open full app |
| Reconnected | Same draft while page remains open | Health refreshed. Reopen full app and authenticate as needed | No promotion to server confirmation, replay, upload or merge |

The local-server row requires the application frontend too for a fresh authenticated launch. A reachable API alone cannot reconstruct Next assets. A phone's localhost is the phone. The desktop Docker model does not run in a PWA.

## Implementation and trust boundaries

Next App Router serves /write outside React layouts, plus /sw.js and app/manifest.ts. The short writing route needs neither hydration nor the authenticated header. The production header initializes the worker and links to writing with a full navigation. The manifest starts at /write with root scope, standalone display, any orientation, teal waveform icons at 192 and 512 pixels and a maskable 512 entry. Docker now copies public icons and the existing stream worklet. No added npm, Python or inference dependencies, schema, API body or migration changes.

The worker uses only the bundled public HTML, system fonts, inline styling and a hash-authorized script. One SHA-256-versioned cache stores one synthetic document. No fetch result is ever inserted. The worker serves its trusted embedded copy immediately, so a modified cache entry cannot supply code or headers. It repairs missing or mismatched entries on /write. The disk redundancy buys recovery without waiting on Cache Storage. Installation waits for a successful write. A failed replacement leaves the active version in control. During an update both versions can exist. Native waiting, no skipWaiting, automatic refresh or forced takeover. Activation removes only older entries in this cache namespace. No queue or client-state transfer.

Only same-origin top-level GET navigations on the explicit app list fall back after a fetch failure, 6.5 second header timeout or 5xx. /write is local first. Other HTTP errors remain visible. API, Authorization, non-navigation, RSC, prefetch, streaming, POST, audio, history data, confirmations and Next assets are outside caching. A navigation to /history offline returns the same anonymous document. A successful HTML response followed by chunk loss can still break the full app. Bookmark /write. The worker cannot rescue a first visit before installation. API fetches use no-store and reject redirects. FastAPI trace middleware adds no-store including authentication errors and health. No assurance about independent proxies or old browser caches.

The public board uses groupCards with six reviewed English and Hindi choices from the existing needs, requests and feelings seeds. Buttons only populate an empty draft. There is no tapToSpeak, account lookup, cloud routing or speech synthesis request. The native keyboard, visible focus, skip link, short status, 48/64 px controls, no motion, collapsible settings, preserved whitespace, doubled text, contrast and simple large-control preference follow Phase 10. Offline display choices are independent of server preferences. No request for account settings. No auto-detection of message language. Use Edit or Clear. No draft recovery after navigation.

The only routine network probe is credential-free /healthz on pageshow, browser connection events and explicit checks. It aborts superseded probes and times out after 3.5 seconds. Unchanged status text is not rewritten. Browser indication does not prove internet. A valid response indicates reachability only. Local Whisper requires the matching provider, ready flag and closed circuit to report readiness. Malformed health contracts do not imply capability. No periodic polling, login checks, cloud tests or remote fallback. Other API version skew may still need reopening a compatible build.

## Storage and risks

| Category and purpose | Owner, consent and lifecycle |
|---|---|
| Worker registration, code, cache and public assets | Shared origin, initialized on visit. Public only. Until replacement, eviction, unregister and site-data removal. Retained across account changes. One document per version. Browser-managed manifest/icon caching separate |
| localStorage sv_display_theme, spacing, simple, large, zoom, contrast | Browser layout choices, shared across logins, explicit controls only. Fixed value sets, no expiration until changed or cleared. Writing reads roomy, simple, large and its own zoom and contrast. No server preference copies |
| localStorage sv_token | Sensitive pre-existing account credential set by login. Server expiry and revocation enforced on requests. Local string may outlive validity until login replacement, logout, deletion, handled 401 or site clearing. No offline authority. Shell never reads it |
| sessionStorage sv_pending_audio | Legacy sensitive unowned audio reference. No current producer. Removed on full app mount and account transition where accessible. Retired automatic fresh-query transcription. Use explicit workspace recording and review instead |
| Draft, selected phrase and presentation | In-memory per document, 4000 UTF-16 units, user input only. Clear on request, page exit and observed token/storage reset. No durable storage, account transfer, analytics, sync or training consent implied |
| IndexedDB, background sync, private cache | No new stores, jobs or permissions. No private audio, generated speech, message, translation, confirmation, personalization, dataset or vocabulary persisted by this feature. Existing server retention and consent remain authoritative |

Logout and account deletion leave the SPA via location replacement. Full pages hide on persisted page exit and reload on history restoration. Existing account-change listeners invalidate playback and reload other account tabs. A suspended device cannot learn of remote revocation immediately. No guarantee of wiping OS snapshots, keyboard learning, clipboard, extensions or local device access. Close shared tabs and sign out. Browser storage is not treated as encrypted. No account data in the shell even if token removal fails. Blocked storage can prevent full login or installation. The loaded writing page remains usable.

A compromised origin could replace a worker. Require trusted HTTPS delivery, restricted release access and integrity review. Static script hash, frame denial, no referrer, textContent, no forms, no third-party code and no user-controlled template interpolation limit exposure. These controls do not protect against a malicious signed-in origin or compromised deployment. Phase 14 remains required.

## Interruptions

Existing recorder controls support cancellation and explicit stop. LiveRecorder fails on socket closure, releases resources and rejects stale generation or sequence events. Workspace abort signals and review state guard finalization, reconstruction, translation and confirmation. Check server history before repeating an action of unknown outcome. Cancellation cannot recall transmitted bytes. Phase 9 cancels superseded playback, rechecks exact text and requires explicit repeat. Already authorized local playback can continue until stopped. Settings retain the existing active-page serialization and failed-save notice. Review settings before manual retry. No offline queue, operation identifiers or background retries added. The public page does not copy an existing workspace draft. Finish or preserve it deliberately before leaving. A complete disconnect matrix across all stages, including provider timeouts and device playback, is outstanding.

## Runtime and language evidence

The model.bin SHA-256 matched [Phase 4](phase4-local-asr.md), 3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb. Config, tokenizer and vocabulary present. Docker Linux engine pipe unavailable this session. No new inference or native Windows import. [Phase 7A](phase7a-runtime-results.md) and [commands](phase7a-local-docker.md) document actual CPU INT8 with read-only mount, no network, 4 CPUs and 4 GiB. The local provider requires local files. Test API reported unconfigured meta-asr. Keep cloud providers disabled and verify routing before any local-only recording. [Phase 8](phase8-results.md) provides limited typical-speech evidence only.

Chrome enumerated five English entries with [localService](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesisVoice/localService) and zero Hindi. Windows System.Speech listed David and Zira en-US. Enumeration does not prove offline output. [Phase 9](phase9-results.md) previously measured 371 ms click to Playing for muted David, no audible verification. Prioritize owner-enabled OS voices. [Microsoft lists Hemant and Kalpana](https://support.microsoft.com/en-gb/accessibility/windows/narrator/appendix-a-supported-languages-and-voices). Availability in Chrome and Linux varies. No installation, redistribution or Hindi/Hinglish playback here.

[Piper Hindi Rohan medium metadata](https://huggingface.co/api/models/rhasspy/piper-voices/tree/main/hi/hi_IN/rohan/medium) reports 63,221,984 ONNX bytes and 6,357 configuration bytes, 63,228,341 total excluding engine and phonemizer. The [voice card](https://huggingface.co/rhasspy/piper-voices/blob/main/hi/hi_IN/rohan/medium/MODEL_CARD) references IITM data. Repository MIT metadata alone cannot clear voice rights. [Engine licensing](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md) is GPL-3.0-or-later. Review source provision, notices, linking, bundled components and voice redistribution separately. No approval or recommendation to ship. After rights review and owner approval only, isolate a CPU backend behind Phase 9, initially budget four x64 cores on a 16 GiB host with ASR active. These are proposed test resources, no proven minimum. Verify hashes, Windows policy and Linux packages, deny egress, measure cold/warm startup, peak RSS, CPU, first sound, cancellation and failure. Compare OS baseline with bilingual listeners on names, numerals, negation, Devanagari, Roman Hindi and code switching. No measured cost, pronunciation or mixed-language guarantee.

[ONNX Runtime Web](https://onnxruntime.ai/docs/get-started/with-javascript/web.html) and [Transformers.js](https://huggingface.co/docs/transformers.js/index) offer WASM CPU and optional WebGPU paths. Feature-test browser GPU and operator support. Threads bring isolation requirements. [Whisper tiny ONNX listing](https://huggingface.co/api/models/onnx-community/whisper-tiny/tree/main/onnx) gives 10,124,977 encoder and 30,719,241 merged decoder INT8 bytes before tokenizer, runtime and working memory. This is a sizing example only. Check converted model license and provenance separately from [upstream Whisper](https://github.com/openai/whisper). Multilingual English/Hindi potential does not establish code switching or atypical-speech quality. Mobile RAM, GPU copies, thermal cost, eviction, asset integrity and version maintenance are unresolved. No engine, model downloads or benchmarks justified.

## Reproduction and evidence

Use the isolated loopback setup in [Phase 10](phase10-results.md), fresh test secret, temporary storage and disposable SQLite initialized by the app. Use production Next standalone with public and .next/static copied. Run from frontend with installed Playwright Core 1.65.0 and Chrome 159 via PLAYWRIGHT_CORE_PATH and CHROMIUM_PATH. No personal profile or private test content.

- Next 16.5 production build, tsc --noEmit and Vitest 50/50 passed. React 18 deprecation remains. Backend pytest foundation, Phase 7 streaming, Phase 8 language API and Phase 9 speech passed 30/30 with deprecation warnings. No schema change. An initial disposable SQLite Alembic upgrade failed at ALTER COLUMN session_id DROP NOT NULL. Used existing SQLite create_all test path. No migration success or PostgreSQL check claimed.
- node tests/phase10-browser.cjs passed authenticated recovery, keyboard, reflow and 18 axe scans with no reported violations. Some contrast checks incomplete. Simulated microphone, socket and provider paths. A preliminary Core 1.61.1 run timed out on the provisional fixture. The documented 1.65.0 harness passed.
- node tests/phase11-browser.cjs passed actual Chrome network emulation, reload, anonymous writing, board, keyboard presentation, literal markup, 320 px doubled contrast axe scan, two disposable logins and logouts, private cache exclusion, offline RSC failure, recovery without upload, corrupted entry repair and cross-tab clearing. Simulated blocked storage, aborted backend, stale probe and local-ready response. Only /write in Cache Storage. No IndexedDB or sessionStorage entries observed. localStorage held sv_token during login and two display flags after logout and display changes, 42 UTF-16 code units for both key/value pairs combined. No expiration test for the server's real clock.
- node tests/phase11-update.cjs passed persistent temporary profile installability check (zero Chrome errors), simulated quota rejection and broken worker, actual two-tab waiting, activation and owned cleanup with loopback version fixtures. Incognito reported in-incognito. OS installation and standalone launch unverified. Cold setup initially failed due to CSP worker blocking, corrected with worker-src self. Detach CDP diagnostics before network emulation.
- Latest single Windows desktop sample, cold profile /write navigation 105 ms, 4,090 transfer bytes including response overhead and 8,882 decoded bytes. Worker ready by 167 ms from navigation start, including page load, not isolated installation CPU. One cached body 8,882 bytes excluding browser metadata and worker script. Warm offline /board fallback to editor 81 ms. Reconnection to reachable indication 46 ms on loopback. No mobile extrapolation or percentiles.

## Acceptance ledger

| Engineering criterion | Assessment |
|---|---|
| 1 Manifest | Pass in Chrome eligibility and icon checks. Installation open |
| 2 Lifecycle | Pass for tested install failure, activation and waiting |
| 3 Shell | Pass after initialization in Chrome |
| 4 Accessible writing | Automated subset passed. Manual and user evidence open |
| 5 Capability reporting | Browser, server and model flags separated. No live cloud or Hindi proof |
| 6 Static caching | Pass for isolated public document |
| 7 API exclusion | Pass in exercised workflows and by construction |
| 8 Logout and switching | Local transitions passed. Remote revocation and device review open |
| 9 Confirmation | Preserved. No public speech action |
| 10 Loss | Writing passed. Full interruption matrix open |
| 11 Reconnect | Draft preserved without replay in browser test |
| 12 Bounds | One public body per version, fixed settings and bounded draft. Device eviction open |
| 13 Updates | Controlled upgrade and failed replacement passed. Fleet rollback open |
| 14 Tests | Targeted browser and backend suites passed. Physical and cross-browser open |
| 15 Frontend | Tests, types and production build passed |
| 16 Runtime limits | Recorded above |

Original basic communication and clear status passed for initialized anonymous writing only. Online AI failure coverage remains partial. Private configured boards, authorized IndexedDB text and deletion, offline device speech, sync deduplication and conflict resolution remain unverified. No sync implementation means no duplicate uploads by this shell, not a sync pass. Logout verified only within the tested scope. No full Phase 11 acceptance. Gates B/C unverified. Phase 12 blocked. ADR 0013 preserves Phase 13 implementation and Phase 17 verification of 50 sessions.
