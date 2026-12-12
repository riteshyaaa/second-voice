# Phase 10 findings · 2026-12-12

Pre-change source inspection, ordered by communication impact. Potential contrast and reflow failures are hypotheses until measured.

|Priority and surface|Finding|Check after change|
|---|---|---|
|1 Workspace, Recorder and LiveRecorder|Idle says Listening. Hold/tap and dwell imply gestures. Batch pause unused. Permission, conversion, stale results and disconnects can leave conflicting actions. Live startup may outlast cancellation.|Cancel at each stage, stop tracks and reject late output.|
|1 Review, CandidatesPanel, DiffView and playback|Editor replaces suggestion display. Keep original rejects. Edits and new input can leave old review or speech. Raw errors and vanishing notices impede recovery. Technical evidence competes with safety warnings.|Immutable evidence, explicit choices, guarded transitions and no automatic speech.|
|1 Navigation, board and typing|Samples first, duplicated navigation, small header controls, below-fold alternatives, destructive card action by favorite. No direct written display.|Keyboard path, targets and narrow reflow.|
|2 Settings, onboarding and shell|Unmanaged overlay focus, incomplete radio semantics, misleading dwell claims and calibration acknowledgment. Pixel typography limits scaling, filter contrast and page-only preference restoration. Fixed header risks obscured focus.|Native dialog, escape and return, optional setup, reload, themes and zoom.|
|2 Home, login, register, history, learning, calibration, vocabulary, personalization and footer|Mixed legacy palettes, opaque labels, icon-font dependence, rows and small links risk contrast, clipping and errors. Public demo tabs lack tab behavior.|Shared tokens, native actions, form names and route scans.|

See [results](phase10-results.md) for automated and browser evidence. Manual AT, physical devices and consenting user evidence are distinct open categories.

## Post-change evidence · 2026-12-12

- Automated axe-core checks across 18 states reported zero violations. Ten scans returned incomplete color-contrast checks. Solid token unit checks passed independently.
- Direct Playwright Core exercised authenticated workflows, simulated microphone and keyboard inputs. An early 375 px screenshot showed excessive header height. Reviewing the revised 375 px and desktop screenshots showed recording, typing and written-display controls together. The 375 px header fell from about 195 to 109 CSS pixels. Post-confirmation editing now keeps keystrokes in the editor. A browser test asserts focus through sequential typing.
- No manual screen reader or human keyboard session, physical-device observation, qualified language assessment or genuine target-user trial was conducted. [Protocol](phase10-manual.md) and [full evidence](phase10-results.md) retain those milestones.
