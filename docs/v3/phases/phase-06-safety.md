# Phase 6 — Evidence reconstruction and semantic safety

2026-12-29 · [Focused Spark review](../decisions/0033-communication-trials.md) separates approved matches from evidence and binds matched corrections to the review revision. Speech still requires exact confirmation.

**2026-12-28 · Gate A engineering.** Local-only rules, single-pass spelling, quantity and role guards, explicit answer previews and revision checks protect the confirmation flow. Heuristics still require speaker review. [Details and limits](../decisions/0030-local-voice-review.md).

**Priority/class:** M / critical. **Prerequisites/dependencies:** 0–1, 4 evidence as available. **Status:** IN PROGRESS (Gate A engineering; Gate B effectiveness pending).

## Objective and technical requirements

Extend structured outputs, source-labelled candidates, alignment/provenance, changed-word display, vocabulary retrieval, candidate ranking, contradiction, similarity/NLI where justified, entity/number/negation/time/intent/language checks. Apply stronger safeguards for medication, dosage, consent/refusal, pain/emergency, relationships, money, and location. On weak evidence show original, uncertainty, supported alternatives, accessible clarification, editing, typing and board routes; do not invent missing words as fact. Separate instructions, memory, transcripts, and acoustic evidence against injection. Preserve and strengthen server-side confirmation, with tests for negation/entity changes, provenance, reject/edit/clarify, and adversarial bypass.

## Existing components to reuse

Guards, candidates, clarification, confirmation gate.

## Actionable implementation plan

1. Inspect the named existing components and record missing behavior versus the requirements above.
2. Define interfaces, data flow, failure handling, metrics, and measurable acceptance checks for this phase; verify external model/API/license claims against official sources.
3. Implement the smallest coherent change, migrations and compatibility handling where required.
4. Add phase-specific unit, integration and real-path tests; separate simulated checks from external inference or user evidence.
5. Measure accuracy, latency, accessibility and resource effects as applicable. Update evidence, risks and status.

**Recommended technology:** Extend the components above. Introduce the technologies named in the requirements only after verifying fit, license, operating cost and failure behavior. Record major choices in an ADR.

## Deliverables and acceptance criteria

Meaning/entity and injection regression suite, immutable provenance. The detailed acceptance criteria are in the requirements above and ../acceptance-criteria.md. Mark VERIFIED only when each applicable criterion has dated evidence.

## Testing, security, accessibility and risks

- **Testing strategy:** Unit and integration checks for changed modules; direct API/real workflow checks for critical paths; full regression before phase acceptance. Use the phase-specific tests and measures stated above.
- **Security/privacy:** Threat-model new data flows, authorize every resource, bound work, protect secrets and artifacts, preserve consent/retention/deletion, and audit the confirmation boundary.
- **Accessibility:** Keep a keyboard and microphone-free communication route; test changed controls with screen-reader, focus, touch target and timing needs as relevant.
- **Potential risks/external blockers:** See requirements above, ../technical-debt.md and ../implementation-status.md. Document lack of licensed data, provider access, hardware, participants or infrastructure as BLOCKED rather than inventing results.

## Actual implementation findings, 2026-12-06

The accepted roadmap already permits this engineering after Gate A, Phase 1 and available Phase 4 evidence; blocked Phase 5C is independent. [ADR 0010](../decisions/0010-phase6-semantic-discrepancy-engineering.md) records the conservative guard extension and compatibility choice. Existing ASR provenance, immutable original transcript, approved contextual retrieval, bounded clarification, suggestion rows, confirmation event, speech gate, typed fallback and board were reused.

The existing guard now flags question punctuation, added names, pronoun and direction substitutions, request/refusal/consent wording, and added/omitted/substituted content words in addition to its earlier negation, number, date, modal, conditional, unit and medical checks. These are lexical review prompts, not semantic correctness. A provider proposal with flags abstains; the original remains intact and the flagged proposal is retained as a labelled candidate. Unguarded alternatives no longer manufacture question or politeness changes. The visible diff is computed from actual text rather than a model-authored list. Provider output shape, length and total JSON response are bounded; errors return a generic labelled fallback without copying provider details. The reconstruction prompt isolates all input fields as untrusted data. A rejected suggestion cannot later be confirmed through its ID; the owner may confirm the original. The browser requires the edit-specific confirmation action for changed visible text and displays an alternative warning. It can abort its reconstruction request and ignore a late response while retaining typing and board access; this does not prove that a remote provider stopped work already in progress. The legacy eight-category preservation report now explicitly lists additional discrepancy categories and labels its rate as non-probabilistic.

**Changed implementation files:** `backend/app/services/reconstruction_service.py`, `muse_spark_service.py`, `prompts.py`, `evaluation_service.py`, `backend/app/api/feedback.py`, `frontend/lib/api.ts`, `frontend/app/communicate/[sessionId]/page.tsx`, browser harness and `backend/tests/test_phase6_semantic.py`. **Schema/migrations/product dependencies:** none. A temporary Playwright Core package was installed outside the checkout solely to run the existing browser harness.

**Synthetic verification:** 20 focused Phase 6 tests passed, including one final test added after the full run; earlier combined Phase 6/evaluation tests passed 28/28 and focused reconstruction/evaluation/clarification passed 36/36. Final sequential full backend after application code changes: **257 passed, 1 skipped**; the one later added test passed in its focused run. Frontend Vitest: **40 passed**; TypeScript and Next 16 production build passed. Direct Chromium browser harness: **11 passed** against disposable local services, synthetic microphone and a speech invocation spy; this includes cancel/late-result behavior, exact edited confirmation, rejection, original preservation, locked speech and board fallback. An earlier full run concurrent with frontend build had one Phase 5B synthetic worker failure; its isolated retry and the final sequential full run passed. No live reasoning provider, target-speaker, physical microphone, audible TTS, manual screen-reader or semantic effectiveness measurement occurred.

**Remaining original criteria:** independent source-audio/intended-message annotation, held-out English/Hindi/Hinglish meaning and entity retention, measured false flags and misses, clarification and abstention burden, live-provider adversarial output checks, comprehensive accessibility and real-user observations. The source transcript is immutable, and suggestions, corrections and confirmation events form an audit trail; a separate editable draft revision journal does not exist. Client abort can cancel a cooperating in-process provider task, but remote computation/billing termination is not verified. Phase 5C and Gates B/C remain blocked/unverified. Phase 6 overall acceptance remains open; synthetic cases must never be described as target-speaker effectiveness.

## Engineering hardening, 2026-12-06

The focused audit found server work could continue after the browser aborted, older requests could persist after newer ones, duplicate confirmation could create another approved message, client-supplied provenance could mislabel an edit, and Spark's response cap followed full HTTP buffering. The existing transcript/suggestion/approved-message/confirmation records were retained. A nonconfirmable processing suggestion is now the durable ordering token; cancelled, superseded and failed requests remain in the audit trail under the existing owner and retention cascade. A same-process task registry cancels older work, while latest-suggestion checks reject stale cross-process results. The server watches for request disconnects and cancels the provider task; HTTPX streaming now enforces a 32 KiB cap before JSON parsing. Spark input JSON, nested response structure, completion tokens, timeout and per-process concurrency are bounded. Confirmation and rejection use conditional state transitions; the server derives stored accepted/edited/original provenance from final text, and speech continues to use the exact stored approved text. No schema, migration, new product dependency or Phase 7 implementation was added.

Medication and emergency term substitutions now receive a specific review prompt, including English, Hindi and Hinglish synthetic examples. Lexical flags remain fallible. Focused tests cover streaming cap, malformed structure, cooperative HTTP cancellation, simulated disconnect, same-transcript concurrent requests, stale and duplicate confirmation, exact speech text and original preservation. The direct authenticated Chromium check used a demo text sample and observed original visibility, locked speech before confirmation, unlocked speech after confirmation and board navigation; no physical microphone, audible speech or live provider was used. **Final test counts and limitations are recorded in the build log.** Phase 6 overall remains IN PROGRESS pending all original Gate B effectiveness requirements. Owner accepted ADR 0011 on 2026-12-06; verified 6A engineering permits Phase 7A work, while 6B and 7B remain outstanding.

## 2026-12-28 · Gate A engineering

Text providers share draft checks, deduplication and the existing confirmation requirement. [Speech choices and remaining evaluation](../decisions/0031-speech-options.md).
