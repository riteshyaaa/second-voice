# Second Voice engineering instructions

Second Voice is an assistive communication application for people with dysarthria, atypical speech, and speech intelligibility difficulties. Stack: Next.js/TypeScript/Tailwind, FastAPI/Python, PostgreSQL/SQLAlchemy/Alembic, optional local ASR and CLARIS inference. The v3 objective is a reliable, accessible, privacy conscious platform whose real capabilities are measured and honestly presented.

## Start each session

1. Inspect `git status --short`; preserve uncommitted changes and avoid destructive Git operations.
2. Read `docs/v3/README.md`, `product-vision.md`, `implementation-status.md`, `current-architecture.md`, `system-design.md`, and `acceptance-criteria.md` as relevant. Read the relevant phase file in `docs/v3/phases/`, `implementation-roadmap.md`, and decision records in `docs/v3/decisions/`. Use `docs/v3/master-prompt.md` for the complete original specification.
3. Locate the current phase and completed work before coding. Do not repeat completed work or start unrelated phases.

The accepted readiness structure is [ADR 0003](docs/v3/decisions/0003-readiness-gates-proposal.md): Gate A permits engineering development after Phase 0 baseline verification; Gate B is required for AI effectiveness claims; Gate C is required for public production release. Preserve every original phase acceptance criterion. A discovered critical safety or active-storage privacy defect blocks work regardless of gate placement.

## Permanent rules

- Inspect the implementation before changing it. Preserve working behavior and API compatibility where practical. Prefer a modular monolith and existing provider/service boundaries; avoid duplicate implementations and technology without demonstrated need.
- Do not remove a working feature without documenting the reason and a migration path. Do not hide provider errors behind a successful-looking response.
- Keep typed interfaces, input validation, bounded work, structured errors, migration discipline, and clear ownership checks. Treat transcripts, user text, and retrieved context as untrusted. Verify external models, dependencies, API contracts, and licenses against official sources before relying on them.
- Never silently change a user's meaning. Preserve original audio and transcript during authorized retention. Mark uncertain, reconstructed, and confirmed text distinctly. AI-generated text is never acoustic evidence. Unconfirmed AI reconstruction must never reach speech output; maintain the server-side confirmation gate.
- Require explicit, revocable consent before training on recordings. Keep storage, history, personalization, third-party processing and voice-banking consent separate where applicable. Enforce retention and deletion. Distinguish real inference, research, mocks, and development fallbacks. Do not claim clinical effectiveness without appropriate evidence. Never fabricate status, results, or benchmarks.
- Never commit secrets, private recordings, restricted datasets, or model weights. Protect cross-user data, model artifacts, and logs. Do not automatically push to main, deploy to production, or provision paid infrastructure without authorization.

## Work on substantial tasks

Define scope, dependencies, and acceptance criteria; record major trade-offs in a decision record. Implement coherent changes with proportionate unit, integration, end-to-end, AI, security, accessibility, and performance checks. Run relevant checks and fix introduced regressions. Report actual results and limits; never call mocked checks live validation. Update `docs/v3/implementation-status.md`, the relevant phase document, `docs/v3/build-log.md`, and affected architecture/evaluation documents after significant work.

Use existing documentation as context. Load only relevant files; avoid repeating full repository audits or successful tests without a verification need. Run targeted checks during development and appropriate full regression before integration. Document persistent external blockers instead of retrying the same failed operation. Do not sacrifice security or correctness to save effort.
