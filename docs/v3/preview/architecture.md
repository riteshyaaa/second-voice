# Local architecture · 20A

The [stage runner](../../../backend/scripts/stage.py) combines the [replica configuration](../../../docker-compose.phase13.yml) with the [TLS overlay](../../../docker-compose.stage.yml). The separate desktop browser check runs one API with temporary SQLite and no weights.

```mermaid
flowchart LR
 U[Browser workspace] -->|HTTPS and WSS loopback| N[nginx]
 N --> W[Next.js]
 N --> A[FastAPI 1]
 N --> B[FastAPI 2]
 A & B --> P[(PostgreSQL 16)]
 A & B --> D[(Private audio volume)]
 A & B -->|Unix socket| R[Isolated ASR process]
 M[Verified read-only CT2 bundle] --> R
 J[Alembic migration job] --> P
 U --> F[Installed public writer]
```

Keep authorization, reconstruction and confirmation together in a modular monolith. PostgreSQL coordinates leases, admission, ticket replay and revocation across replicas. Short transactions let native decoding finish outside database locks. The worker has neither network nor DB credentials. One shared native slot limits throughput even with two APIs.

```mermaid
sequenceDiagram
 participant U as Workspace
 participant A as API
 participant D as PostgreSQL
 participant R as Worker
 U->>A: Authenticated one-use ticket request
 U->>A: Open WSS and authenticate
 A->>D: Consume ticket and acquire session lease
 loop Bounded ordered PCM frames
 U->>A: Audio
 A-->>U: Acknowledgement
 A->>R: Eligible provisional window
 R-->>A: Recognition
 A-->>U: Revisable partial
 end
 alt Cancel or lose authority
 A->>D: Invalidate or check generation
 A-->>U: Stop without publishing stale results
 else Finalize
 A->>R: Decode full utterance
 R-->>A: Text and timing evidence
 A->>D: Recheck authority and persist original
 A-->>U: Final transcript
 U->>A: Request reconstruction
 A-->>U: Suggestion or clarification
 U->>A: Confirm exact reviewed text
 A->>D: Store owner-bound approval
 U->>A: Request speech by approved ID
 A-->>U: Authorized output or explicit error
 end
```

- Batch audio goes through validation and conservative preprocessing. Streaming uses 16 kHz mono PCM and a separate final pass. Silence alone must not decide the speaker is finished. A fresh ticket starts a new attempt. [Transport](../decisions/0012-phase7-streaming-transport.md) and [distributed state](../phase13-state.md).
- A session owns audio records, transcripts attach to audio and suggestions to transcripts. The typed route bypasses recognition. Language hints and allowed vocabulary or corrections can influence a suggestion. Rules, uncertainty checks and clarification preserve the original. Cloud reasoning requires explicit permission. Generated text never increases acoustic evidence. Edits lock playback again. The API checks ownership, binding and current approval before returning output. Directly authored writing and board controls have separate paths. [API](../../api.md) and [speech](../tts-capabilities.md).
- Audio retention is optional. History can remain without audio. Calibration, contextual use, training and external processing have distinct controls. The synthetic job and registry path cannot authorize serving. Restrict artifact access, revoke pending publication and retry interrupted deletion. Database commits and filesystem removal are separate. Restores stay quarantined until deletion and withdrawal are reconciled. [Lifecycle](../phase15-results.md) and [recovery](../backup-disaster-recovery.md).
- Keep transcripts and credentials out of diagnostics. Check liveness, readiness, model readiness and protected /ops separately. Loss of PostgreSQL impairs readiness. Worker loss blocks recognition while writing remains available. Restart and verify actual inference. [Operational evidence](../phase16-results.md).
