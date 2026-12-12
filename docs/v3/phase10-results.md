# Phase 10 engineering assessment · 2026-12-12

**IN PROGRESS.** The independent engineering subset passed the checks below. [ADR 0017](decisions/0017-phase10-accessibility.md) allows this work on the tested Phase 6–9 boundaries. All original requirements remain. Gate A stands. Gates B and C are unverified. Phase 11 is not ready or authorized. It depends on Phases 10 and 14.

## What changed

The [pre-implementation register](phase10-findings.md) identified misleading idle and gesture cues, crowded navigation, editor and suggestion conflation, missing pause and stale-result risks, inaccessible settings, authorization friction and reflow risks. The [design guidelines](accessibility-guidelines.md) map the changes to the WCAG 2.2 AA target.

- Frontend app layout, globals.css, tailwind.config.ts, Header and Footer now use system fonts, semantic light, dark and high contrast colors, rem typography, visible focus, a skip link, responsive wrapping and larger controls. Core navigation stays visible. More leads to history, vocabulary, personalization, calibration, help and logout. Login and registration include autofill metadata. History provides loading and retry feedback. Secondary routes use shared spacing and forms.
- Settings, Guide, onboarding and lib/display.ts replace a simulated wizard and misleading calibration acknowledgment with a skippable guide and native modal preview. Language and script setup remain in Settings and Communicate. Name entry remains in Vocabulary. Calibration stays on its existing optional route. The account API stores scale, contrast, reduced motion, speech and language choices. Only theme, spacing, simple and large layout choices use browser display keys shared across accounts. Browser and OS preferences remain available.
- Communicate, board, CandidatesPanel, DiffView, AudioPlayer, Waveform and lib/{audio,streaming,playback,api}.ts reuse the current microphone, meter, live transport, suggestions, clarification, board, account and speech services. A written display needs no inference. Typed speech explicitly submits reviewed text to the authenticated authored path. Card taps confirm exact phrases. Simple mode increases targets, moves favorites up and collapses settings. Board deletion requires management mode and confirmation. Review keeps warnings visible, with optional technical detail. Keep original copies evidence into the editor. Reject records rejection. Edits relock speech. Refresh review keeps edited words when an approval has consumed the previous proposal.
- English UI and language selections support English, Hindi and Hinglish intent, Devanagari, Roman and mixed writing. Text remains escaped and unchanged. Script selection is advisory. Explicit translation and spelling preview remain separate. Mixed content has no guaranteed per-word language detection. The interface has no complete localization.
- Existing JSON, file, session and WebSocket contracts remain authoritative. No server implementation, schema, database migration or runtime package changes. Added only [axe-core](https://github.com/dequelabs/axe-core) 4.10.3, MPL-2.0, to devDependencies and lockfile. No telemetry, cloud fallback, model training, cloning, partner mode or offline subsystem was added.

## Original outcomes

|Outcome|Evidence and decision|
|---|---|
|Core keyboard communication|Browser subset passed for skip, tab, activation, typing, review, confirmation, re-edit and recording. Independent human walkthrough pending.|
|Desktop, tablet, mobile|Viewport subset passed for portrait and landscape. Physical input and virtual keyboard pending.|
|Screen-reader-understandable critical controls|Labels, roles, status regions and native dialogs implemented. Narrator and NVDA pending.|
|Communication without microphone|Written display, typed review, explicit authored speech and board exercised.|
|Documented automated and manual findings|Automated results and screenshot review recorded. [Manual protocol](phase10-manual.md) prepared. No human AT results yet.|
|Real user needs guide decisions|Motor, fatigue and cognitive needs informed defaults. Consenting user and accessibility professional evaluation pending.|

## Engineering criteria

Each pass concerns only the named evidence. No formal WCAG conformance or clinical claim follows.

|#|Criterion|Decision and limits|
|---|---|---|
|1|Primary controls|Pass in Chrome. Visible batch/live, type, board, review, confirm and separate speech.|
|2|Keyboard|Pass on exercised paths. Tab, Enter, Space and sequential keyboard input. Switch and human review pending.|
|3|Semantics and names|Pass on scanned states. Native labels, landmarks, headings, buttons, pressed state and dialog.|
|4|State clarity|Implemented and sampled. Permission, connecting, active, paused, processing, finalizing, review, approval, playing, cancellation and error text. AT interpretation open.|
|5|Focus and navigation|Pass for skip link focus outline, post-confirmation editing and dialog Tab/Escape restoration. Full focus-order review open.|
|6|Targets|Default 48 px minimum control height, 56 px primary capture and 64 px option. Tested visible button, summary, select, textarea and non-checkbox input bounds at least 44 × 44. Native checkbox label and link reach require manual review.|
|7|Responsive layouts|Pass for sampled viewport sizes and 200% application text. Browser zoom and real devices open.|
|8|Multilingual text|Mixed text survived display and review. Explicit phrasebook and spelling checks passed. Linguistic quality and AT pronunciation pending.|
|9|Review and confirmation|Pass for original, suggestion, rejection, editing, locked speech, exact confirmation, refreshed review. Clarification questions, blocking and skip have backend tests. Full reader interaction open.|
|10|Cancellation|Pass for late microphone grants, recorder disconnect simulation, interrupted stop, stale reconstruction, live cancellation and playback callbacks. Physical stop and remote interruption unmeasured.|
|11|Non-AI|Pass for screen-only text, authored approval and board selection. Network loss leaves local written display available on a loaded page.|
|12|Preferences|Pass for persisted display choices, reduced motion, contrast, 200% scale and simple mode. Browser layout choices deliberately device-wide.|
|13|Recovery|Pass for simulated permission denial, failed recognition, failed network request, expired login and unavailable speech paths. Refresh for sent storage requests. Provider exception details suppressed.|
|14|Automation|18 axe scans passed with incomplete color results on 10. Separate solid palette tests passed.|
|15|Frontend regression|50 Vitest tests, explicit TypeScript check and build passed. Authenticated component interactions tested in Chrome.|
|16|Privacy and authorization|No regression observed in targeted tests of ownership, explicit consent, deletion, approval binding, stale rejection and cloud denial. No general security certification.|

## Reproduction and measurements

Windows, local standalone Next.js, Chrome 159.0.8154.58, direct Playwright Core 1.65.0, disposable loopback FastAPI and isolated SQLite with providers unconfigured. Do not use a personal or shared database. Use test environment, temporary storage, a fresh secret, API at 127.0.0.1 port 18000 and CORS for http://localhost:13000. Set NEXT_PUBLIC_API_URL to http://127.0.0.1:18000 for the test build. Serve the standalone output with its public and static files at port 13000. Supply PLAYWRIGHT_CORE_PATH and CHROMIUM_PATH from local installations. Set GATE_A_FRONTEND_URL to http://localhost:13000 and PHASE5A_BROWSER to 1.

From frontend run npm test, node_modules/.bin/tsc --noEmit --incremental false, npm run build and node on each listed browser file. Final unit run took 2.15 s. Next compiled in 2.8 s, checked types in 5.4 s and generated 13 static pages in 650 ms. In one fresh browser context during concurrent local suites, the typing field was visible at the 581 ms measurement after navigation start. Eight JavaScript resources reported 165,481 transferred bytes including overhead and 536,218 decoded bytes before axe injection. These are one-run observations, without a baseline speedup claim. Account metadata, favorites, vocabulary and session details load independently. Recording ticks update once per active second, with meter animation kept outside React and stopped under reduced motion. No p95, long-session memory or field performance estimate.

- tests/phase0-gate-a-browser.cjs with phase5a-browser.cjs passed 17 checks. Real local auth, sessions, API rejection, confirmation, recording consent, revocation, personalization, reference storage and withdrawal, board and logout used synthetic microphone and speech spy. The ASR failure assertion checks the recovery message and HTTP failure without exposing a provider key name.
- tests/phase8-browser.cjs passed language selection, explicit phrasebook translation, Roman preview, locked speech, exact playback, pause, resume, stop, repeat, fixed sample and board using a speech spy.
- tests/phase9-browser.cjs passed authenticated muted Microsoft David device playback, repeat and stop. Preparing, ready, playing and completion were observed at 11, 67, 617 and 5,662 ms from click. These are browser events. No audible playback, pronunciation assessment or physical latency measurement.
- tests/phase10-browser.cjs passed 18 scans and interaction checks. Workspace, review, confirmed, paused, high contrast, expanded, board, calibration, vocabulary and home each had incomplete color-contrast checks. Settings, dialog, dark settings, onboarding, learning, history, login and registration had no incomplete checks. No reported violations. Reflow checks used 320×640, 375×812, 768×1024, 1280×720 and 812×375, also with expanded controls, forced colors and 200% text on the workspace. The suite checks page width and visible control bounds. Browser automation used a real local WebSocket with synthetic audio and a 4.2 s pause for cancellation. Batch success and provisional-to-final success used injected fixtures backed by a manual transcript ID. No new ASR benchmark. Initial test failures included ambiguous labels, the percentage selector, preference update timing and provisional text matching. The final suite uses precise locators and checks saved state after reload.
- tests/display.test.ts checks scale validation and solid token contrast. tests/audio.test.ts adds disconnect and cancellation coverage. No isolated component library was added.
- From backend run the existing virtual environment Python with -m pytest -q on tests/test_{confirmation_gate,audio_consent,phase6_hardening,phase7_streaming,phase8_language_api,phase9_speech,personalization,personalization_review,phase5a}.py (64 passed) and tests/test_{clarification,account_deletion,phase6_semantic}.py (30 passed). No focused skips. Deprecation warnings for React 18, Vite CJS, pytest-asyncio and Starlette/AnyIO remain. The unchanged full backend, PostgreSQL migration and expensive inference suites were outside this frontend regression.

## Open evidence

No manual Narrator, NVDA, switch, physical microphone or phone session, virtual keyboard trial, human listening, target-speaker or professional acceptance. No verified Hindi or Hinglish synthesis. Physical cancellation, multilingual accuracy, real user independence, fatigue, comprehensive accessibility, earlier capacity and deployment requirements remain open. See [technical debt](technical-debt.md), [manual instructions](phase10-manual.md), [Phase 7 runtime](phase7a-runtime-results.md), [Phase 8 evidence](phase8-results.md) and [Phase 9 evidence](phase9-results.md).
