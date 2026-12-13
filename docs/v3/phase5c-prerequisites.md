# Phase 5C prerequisites

Phase 5C is **BLOCKED** after Phase 5B engineering. Before any real acoustic adaptation or activation:

1. Obtain lawful target-speaker recordings with separate, current, revocable storage and training consent, and a documented right to use each source.
2. Lock train, validation and independent final-test partitions with source, session and utterance separation. Complete the original Phase 3 target-speaker evaluation and Phase 4B routing/model evidence.
3. Verify an original trainable checkpoint's identity, revision, SHA-256, license, safe loading, trainer compatibility and runtime export path. The existing CTranslate2 binary is not trainable.
4. Review and pin a safe training dependency environment outside the insecure research sidecar; measure CPU/GPU memory, disk, time, cancellation and export behavior on authorized data. Obtain any needed compute authorization.
5. Implement a trusted real trainer and evaluator with bounded checkpoints, reproducible locks and lineage. Compare baseline, candidate, merged and final serving artifacts on held-out data with the Phase 3 scorer and failure accounting.
6. Predeclare validation-based promotion criteria, use final test only as a locked veto/report, review critical words, language regression, privacy and memorization risk, and keep owner activation separate from eligibility.
7. Verify user-isolated inference loading, integrity checks, consent revocation, rollback, deletion, baseline fallback and the server speech-confirmation gate with real artifacts and current permissions.

Gate B still requires actual target-speaker effectiveness evidence. Gate C still requires public-release security, accessibility, operations, backup/replica and physical-device evidence. No Phase 6 work follows from this checklist.
