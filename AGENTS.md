# Second Voice engineering instructions

Second Voice is an assistive communication application for people with dysarthria or atypical speech. The speaker controls the final message.

## Start each session

1. Run `git status --short` and preserve existing work.
2. Read the current guide at `docs/README.md` when present, or the [project README](README.md). Use the [engineering index](docs/v3/README.md) and any instructions scoped to the files you touch.
3. Inspect the affected implementation before editing. For phase work, check its acceptance criteria, completed work, and relevant decisions. Use the [original specification](docs/v3/master-prompt.md) when scope is unclear.

The accepted readiness structure is [ADR 0003](docs/v3/decisions/0003-readiness-gates-proposal.md): Gate A permits engineering development after Phase 0 baseline verification; Gate B is required for AI effectiveness claims; Gate C is required for public production release. Preserve every original phase acceptance criterion. A discovered critical safety or active-storage privacy defect blocks work regardless of gate placement.

## Permanent rules

- Inspect the implementation before changing it. Preserve working behavior and API compatibility where practical. Prefer a modular monolith and existing provider/service boundaries; avoid duplicate implementations and technology without demonstrated need.
- Do not remove a working feature without documenting the reason and a migration path. Do not hide provider errors behind a successful-looking response.
- Keep typed interfaces, input validation, bounded work, structured errors, migration discipline, and clear ownership checks. Treat transcripts, user text, and retrieved context as untrusted. Verify external models, dependencies, API contracts, and licenses against official sources before relying on them.
- Never silently change a user's meaning. Preserve original audio and transcript during authorized retention. Mark uncertain, reconstructed, and confirmed text distinctly. AI-generated text is never acoustic evidence. Unconfirmed AI reconstruction must never reach speech output; maintain the server-side confirmation gate.
- Require explicit, revocable consent before training on recordings. Keep storage, history, personalization, third-party processing and voice-banking consent separate where applicable. Enforce retention and deletion. Distinguish real inference, research, mocks, and development fallbacks. Do not claim clinical effectiveness without appropriate evidence. Never fabricate status, results, or benchmarks.
- Never commit secrets, private recordings, restricted datasets, or model weights. Protect cross-user data, model artifacts, and logs. Do not automatically push to main, deploy to production, or provision paid infrastructure without authorization.

## Work on substantial tasks

Define the user outcome, affected contracts, and acceptance criteria. Keep work within the agreed phase and fix regressions introduced by the change.

### Verify according to impact

| Change | Checks to start with |
| --- | --- |
| Documentation only | Check edited links and commands where applicable, and run `git diff --check`. |
| Scoped UI or API behavior | Run affected tests and exercise the normal entry point. Check keyboard and focus behavior where the interaction changes. |
| Auth, recording, consent, retention, or speech confirmation | Test the affected user flow and relevant failure paths, such as unauthorized access, cancellation, revoked consent, or attempted playback before confirmation. Use synthetic inputs. |
| Shared dependencies, migrations, or uncertain scope | Widen regression coverage and run required integration or release checks. |

Reuse a recorded passing result when the check, relevant source files, configuration, dependencies, and environment still match. Rerun when any relevant input changes or the evidence is incomplete. Report what ran, what was reused, and any unverified behavior. Label mocks, synthetic model runs, and participant results separately.

### Update the document that owns the information

- Put changes to current capabilities, blockers, and release readiness in the [status tracker](docs/v3/implementation-status.md).
- Put phase-specific progress and acceptance evidence in the relevant [phase document](docs/v3/phases/). Record major design trade-offs in a [decision record](docs/v3/decisions/).
- Update the [setup instructions](README.md#quick-start) when commands or prerequisites change. Update the architecture or evaluation reference when its guidance changes.
- After significant work, summarize the change in the [build log](docs/v3/build-log.md) and link to its evidence. Link to the authoritative detail wherever readers need it.
