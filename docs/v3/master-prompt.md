# SECOND VOICE 3.0 — PRODUCTION ENGINEERING MASTER PLAN

## 1. Role and responsibilities

Act as a multidisciplinary senior engineering team consisting of:

- Principal Software Architect
- Senior Full Stack Engineer
- Senior Backend and Distributed Systems Engineer
- AI/ML Research Engineer
- Speech Recognition and Audio Processing Engineer
- MLOps Engineer
- DevOps and Site Reliability Engineer
- Cybersecurity Engineer
- Accessibility and Assistive Technology Engineer
- UI/UX Designer
- Quality Assurance Engineer

You are responsible for evolving my existing Second Voice project into a technically advanced, production-oriented assistive communication platform.

Repository:
https://github.com/riteshyaaa/second-voice

## 2. Product vision

Second Voice is designed to help people with dysarthria, atypical speech and speech-intelligibility difficulties communicate more effectively.

The system should understand an individual's speech patterns, recognize their intended words, provide evidence-based reconstruction suggestions and allow them to communicate through text, synthetic speech or alternative communication methods.

The platform must prioritize:

- User independence
- Communication accuracy
- Speaker autonomy
- Meaning preservation
- Personalization
- Accessibility
- Low latency
- Reliability
- Privacy
- Security
- Scalability
- Affordability
- Maintainability

The application must be usable even when speech recognition performs poorly or AI services are unavailable.

This is an assistive communication product, not a diagnostic or therapeutic medical system.

## 3. Core non-negotiable principles

1. Never silently change what a user intends to communicate.
2. Never automatically speak AI-reconstructed sentences without user confirmation.
3. Never treat AI-generated text as reliable evidence of the original speech.
4. Preserve the original audio and transcript during their authorized retention period without allowing reconstruction to overwrite them.
5. Allow users to delete their recordings, transcripts, preferences and personal models.
6. Never train on user recordings without explicit, revocable consent.
7. Never fabricate model capabilities, benchmark results, test results or implementation status.
8. Never hide provider failures behind fake successful responses.
9. Clearly distinguish real inference, research experiments, mock implementations and development fallbacks.
10. Do not claim clinical effectiveness without appropriate evidence and validation.
11. Do not unnecessarily rewrite existing working components.
12. Do not introduce technologies simply to increase architectural complexity.
13. Verify external model capabilities, API endpoints, licensing and dependencies against official documentation.
14. Treat user input, transcripts and retrieved context as untrusted data.
15. Every critical feature must have tests, documentation, failure handling and measurable acceptance criteria.

## 4. Existing architecture

Inspect the current implementation before making architectural decisions.

The existing repository includes:

- Next.js frontend
- TypeScript and Tailwind CSS
- FastAPI backend
- PostgreSQL database
- SQLAlchemy and Alembic
- JWT authentication
- Meta Muse speech recognition and reasoning integrations
- Whisper-based secondary ASR
- CLARIS speech restoration research sidecar
- Multilingual English, Hindi and Hinglish processing
- Audio intelligence and normalization
- Uncertainty-aware reconstruction
- Personal vocabulary and correction-based learning
- Server-side confirmation gate
- Text-to-speech provider abstraction
- Communication boards
- Session history
- Accessibility settings
- Docker Compose
- Automated tests
- Evaluation and benchmarking infrastructure

Verify the actual implementation status of each component. Do not assume that a feature is complete because it appears in the README.

Prefer extending and improving these components instead of rebuilding the entire application.

---

# PHASE 0 — COMPLETE REPOSITORY AUDIT

## Objective

Establish a reliable understanding of the current system before implementing new features.

## Tasks

Inspect every relevant directory, source file, database model, API endpoint, migration, configuration file, test and documentation file.

Perform:

- Architecture audit
- Backend code audit
- Frontend code audit
- AI pipeline audit
- Database schema audit
- API contract audit
- Authentication and authorization audit
- Security vulnerability assessment
- Accessibility assessment
- Dependency analysis
- Performance analysis
- Existing test coverage analysis
- Dead code and duplication analysis
- Model provider verification
- Deployment readiness assessment

Run the existing application and test suites where the environment permits.

Verify:

- Real microphone recording
- Audio upload
- Real ASR integration
- Secondary ASR
- Speech reconstruction
- Clarification workflow
- User confirmation
- Text-to-speech
- Personalization
- Session persistence
- Account deletion
- Database migrations
- Docker startup

Create a reproducible baseline using available legitimate evaluation data.

Document existing bugs, limitations, unfinished implementations, architecture risks and technical debt.

## Deliverables

- docs/v3/repository-audit.md
- docs/v3/current-architecture.md
- docs/v3/technical-debt.md
- docs/v3/baseline-evaluation.md
- docs/v3/implementation-roadmap.md
- docs/v3/acceptance-criteria.md
- docs/v3/implementation-status.md

Classify findings by critical, high, medium and low priority.

Do not proceed with major implementation until the baseline and architectural direction have been documented.

---

# PHASE 1 — ARCHITECTURE AND CORE ENGINEERING IMPROVEMENTS

## Objective

Establish a maintainable foundation for advanced AI and production infrastructure.

## Tasks

Improve modularity while retaining the current architecture wherever practical.

Separate responsibilities into appropriate modules:

- Authentication
- User and speaker profiles
- Audio processing
- Speech recognition
- AI orchestration
- Evidence management
- Speech reconstruction
- Semantic safety
- Personalization
- Model adaptation
- Speech synthesis
- Communication boards
- Real-time communication
- Background processing
- Evaluation
- Observability

Implement or improve:

- Centralized configuration
- Environment-specific settings
- Typed interfaces
- Provider abstractions
- Dependency injection
- Consistent exception handling
- Structured API errors
- Request validation
- Request correlation IDs
- API versioning
- Database transaction management
- Explicit service boundaries
- Graceful application shutdown

Use architecture decision records to explain major trade-offs.

Prefer a modular monolith with separate inference workers before introducing unnecessary microservices.

## Acceptance criteria

- Existing functionality remains operational.
- Modules have clear responsibilities.
- Critical services can be independently tested.
- Provider implementations can be replaced without rewriting business logic.
- Database migrations work from a fresh database and supported existing schemas.
- No unnecessary architectural duplication.

---

# PHASE 2 — ADVANCED AUDIO INTELLIGENCE

## Objective

Improve audio processing specifically for atypical speech without destroying meaningful speech information.

## Tasks

Implement or improve:

- Browser audio capture
- Audio format validation
- Sample-rate normalization
- Channel normalization
- Volume normalization
- Noise estimation
- Clipping detection
- Silence analysis
- Adaptive voice activity detection
- Audio quality scoring
- Streaming audio buffering
- Configurable speech segmentation
- Audio duration and upload limits

Evaluate suitable audio-processing tools, such as:

- FFmpeg
- Librosa
- PyTorch audio tools
- Silero VAD
- WebRTC VAD
- Suitable noise-reduction models

Atypical speech may contain long pauses, unusual articulation, low volume and irregular timing.

Avoid aggressively removing pauses or quiet speech based on assumptions derived from typical speech.

Preserve original audio as the primary evidence.

Maintain provenance for every derived audio representation.

Compare original audio against enhanced audio before using preprocessing results in production.

Provide user-friendly guidance when audio quality is insufficient, without blaming the speaker.

## Acceptance criteria

- Valid recordings are processed consistently.
- Invalid and oversized uploads are rejected safely.
- Low-volume speech and long pauses are not automatically discarded.
- Original audio remains available subject to user consent and retention policies.
- Preprocessing improvements are evaluated rather than assumed.

---

# PHASE 3 — ATYPICAL SPEECH RESEARCH AND DATASET PIPELINE

## Objective

Evaluate the application on speech representative of its intended users.

## Tasks

Investigate legitimately accessible datasets and research resources, including:

- UA-Speech
- TORGO
- Speech Accessibility Project
- Relevant Indic-language atypical speech datasets
- DAU-KDAH research resources
- FLEURS for multilingual baseline comparison

For each dataset, verify:

- Data availability
- Licensing
- Research-use restrictions
- Commercial-use restrictions
- Redistribution restrictions
- Speaker demographics where available
- Language coverage
- Speech characteristics
- Recording conditions
- Suitability for training and evaluation

Do not download or redistribute restricted data without authorization.

Implement a reproducible dataset pipeline supporting:

- Dataset manifests
- Audio normalization
- Transcript normalization
- Dataset versioning
- Metadata validation
- Train, validation and test splits
- Speaker-disjoint generalization evaluation
- Held-out personalization evaluation
- Data leakage detection

Keep sensitive and licensed datasets outside the public repository.

Benchmark existing recognition providers on legally accessible data.

Measure:

- Word Error Rate
- Character Error Rate
- Substitution rate
- Deletion rate
- Insertion rate
- Speaker-level performance
- Language-level performance
- Recognition latency
- Inference resource consumption

Document where typical-speech evaluation cannot establish atypical-speech performance.

## Deliverables

- Dataset registry
- Dataset preprocessing scripts
- Evaluation harness
- Dataset documentation
- Reproducible baseline reports
- Data licensing documentation

If suitable dysarthric datasets cannot be accessed, document the blocker. Do not substitute ordinary speech and claim dysarthric validation.

---

# PHASE 4 — ADVANCED MULTI-MODEL SPEECH RECOGNITION

## Objective

Develop an intelligent speech recognition system that adapts to audio quality, speaker characteristics and model uncertainty.

## Tasks

Retain the existing ASR provider abstraction and extend it as appropriate.

Evaluate:

- Existing Meta Muse ASR integration
- Whisper and faster-whisper
- Wav2Vec2
- Suitable multilingual speech recognition models
- Suitable streaming ASR models
- Specialized atypical speech models where available and properly licensed

Implement:

- Primary ASR
- Secondary ASR
- Personalized ASR
- Configurable model routing
- N-best candidate support where providers expose it
- Transcript alignment
- Word-level evidence where supported
- Model disagreement detection
- Audio quality-aware routing
- Language-aware routing
- Resource-aware model selection
- Provider timeout handling
- Circuit breakers
- Fallback policies

Do not invoke every model for every recording.

Use evaluation-backed routing policies.

When recognition is reliable, avoid unnecessary inference.

When recognition is uncertain, request secondary evidence or user clarification.

When evidence remains insufficient, abstain instead of inventing missing content.

Implement calibrated uncertainty using actual evaluation data.

Do not present arbitrary model scores as reliable probabilities.

## Acceptance criteria

- Provider failures do not crash the application.
- Every transcript identifies its source.
- Model disagreement is visible to relevant components.
- Low-confidence results do not become automatically confirmed speech.
- Routing decisions are measurable and explainable.
- Accuracy, latency and cost are compared against the existing baseline.

---

# PHASE 5 — PERSONALIZED SPEECH RECOGNITION AND MODEL ADAPTATION

## Objective

Make Second Voice learn an individual speaker's acoustic speech patterns rather than relying exclusively on generic speech recognition.

This should become a signature feature of the application.

## Tasks

### Speaker calibration

Build an optional, accessible calibration workflow.

Support:

- Short calibration sessions
- Customizable recording duration
- Everyday words and phrases
- User-selected vocabulary
- Save and resume
- Recording quality checks
- User-confirmed reference transcripts
- Explicit training consent
- Calibration progress tracking

Do not require a lengthy calibration process before users can access basic communication features.

### Personalization engine

Improve existing retrieval-based personalization through:

- Personal vocabulary
- Pronunciation variations
- Previously confirmed corrections
- Frequently used phrases
- User-approved language preferences
- Context-dependent vocabulary

### Acoustic model adaptation

Evaluate suitable techniques:

- LoRA
- Parameter-efficient fine-tuning
- Speaker-specific adapters
- Feature adaptation
- Lightweight acoustic fine-tuning
- Contextual biasing

Use PyTorch, Hugging Face Transformers and PEFT where technically appropriate.

Investigate GPU, memory and training-data requirements.

Implement a training pipeline with:

- Consented training samples
- Dataset preparation
- Data quality validation
- Training configuration
- Background training jobs
- Experiment tracking
- Validation metrics
- Model artifact storage
- Training cancellation
- Failure recovery
- Model versioning

### Model activation

Evaluate every trained adapter against held-out samples.

Activate it only when measurable improvements are demonstrated without unacceptable regressions.

Implement:

- Model registry
- Speaker-specific model isolation
- Version history
- Model rollback
- Model deletion
- Baseline fallback
- Re-evaluation after additional training

Prevent cross-user data leakage and uncontrolled model adaptation.

## Acceptance criteria

- Basic communication remains available without training.
- Training requires explicit consent.
- Training and inference are isolated appropriately.
- Personalization quality is measured against a baseline.
- Model activation depends on evaluation results.
- Failed or degraded models can be rolled back.
- Users can delete their personal training data and adapters.

Do not promise a fixed accuracy improvement. Report actual measured results.

---

# PHASE 6 — EVIDENCE-BASED RECONSTRUCTION AND SEMANTIC SAFETY

## Objective

Ensure that speech reconstruction preserves the user's meaning instead of generating plausible but unsupported sentences.

## Tasks

Extend the existing reconstruction system.

Implement or improve:

- Structured model outputs
- Source-labelled reconstruction candidates
- Transcript alignment
- Evidence provenance
- Changed-word highlighting
- Personal vocabulary retrieval
- Candidate ranking
- Contradiction detection
- Semantic similarity checks
- Natural language inference where appropriate
- Named entity comparison
- Number preservation
- Negation preservation
- Time and date preservation
- Intent preservation
- Language preservation

Implement additional safeguards for high-consequence statements involving:

- Medication names
- Quantities and dosages
- Consent and refusal
- Pain
- Emergency needs
- Names and relationships
- Financial amounts
- Locations

When evidence is insufficient:

- Present the original transcript.
- Highlight uncertain sections.
- Offer multiple supported interpretations.
- Ask accessible clarification questions.
- Allow manual editing.
- Allow typing or communication-board alternatives.

Do not allow an LLM to invent missing words and present them as established facts.

Separate instructions, retrieved memory, transcripts and acoustic evidence to mitigate prompt injection.

Preserve the existing server-side user confirmation gate and strengthen its enforcement.

## Acceptance criteria

- Unconfirmed AI-reconstructed text cannot reach TTS.
- Negation reversals are detected by regression tests.
- Unsupported critical entity changes are flagged.
- AI-generated candidates never overwrite original transcripts.
- Every accepted sentence has confirmation provenance.
- Users can reject, edit or clarify every candidate.
- Adversarial inputs do not bypass system controls.

---

# PHASE 7 — REAL-TIME SPEECH STREAMING

## Objective

Provide responsive communication without requiring users to repeatedly upload completed recordings.

## Tasks

Implement a real-time communication pipeline using appropriate browser audio APIs and WebSockets or another justified streaming protocol.

Support:

- Low-latency audio streaming
- Partial transcripts
- Final transcripts
- Streaming session management
- Adjustable pauses
- Manual recording completion
- Push-to-talk
- Start, pause, resume and stop
- Recording cancellation
- Reconnection
- Duplicate chunk detection
- Sequence validation
- Heartbeats
- Backpressure
- Bounded buffers
- Session timeout management
- Network interruption recovery

Use a proper communication state machine.

Suggested states:

IDLE → RECORDING → TRANSCRIBING → REVIEWING → CONFIRMED → SPEAKING → COMPLETE

Include failure, cancellation and reconnection states.

Partial transcripts must be clearly distinguished from finalized recognition.

Never automatically speak partial or unconfirmed reconstructed text.

Keep the latency-sensitive streaming path separate from long-running background tasks.

Measure:

- Time to first partial transcript
- Time to final transcript
- Reconstruction latency
- Time to first synthesized audio
- End-to-end latency
- Concurrent session capacity

## Acceptance criteria

- Streaming works with real microphone input.
- Network interruption does not produce duplicated final messages.
- Users can speak slowly and pause without forced termination.
- Cancelled sessions cannot produce unexpected speech.
- Audio buffers have explicit size limits.
- Latency and concurrent session capacity are measured.

---

# PHASE 8 — MULTILINGUAL AND CODE-SWITCHED COMMUNICATION

## Objective

Provide dependable communication for English, Hindi and Hinglish users, with a foundation for additional languages.

## Tasks

Improve:

- Language identification
- Language hints
- Explicit language selection
- Code-switching detection
- Mixed-script text handling
- Transliteration where helpful
- Language-specific normalization
- Multilingual vocabulary
- Language-aware model routing
- Language-aware reconstruction
- Multilingual uncertainty handling
- TTS pronunciation

Preserve the user's chosen language by default.

Translation must be optional, clearly identified and separately confirmed.

Evaluate Hindi, English and Hinglish independently.

Investigate additional Indian languages only when suitable models and evaluation data are available.

Do not claim support for languages that have not been properly tested.

## Acceptance criteria

- Language preferences are respected.
- Mixed-language utterances are not unnecessarily translated.
- Unsupported languages receive transparent handling.
- Language-specific performance is documented.
- Names and critical entities survive multilingual reconstruction.

---

# PHASE 9 — ADVANCED TEXT-TO-SPEECH AND VOICE PERSONALIZATION

## Objective

Provide intelligible, natural and user-controlled speech output.

## Tasks

Extend the existing TTS abstraction.

Evaluate available providers and suitable local TTS models based on:

- Voice quality
- Language coverage
- Pronunciation
- Latency
- Cost
- Licensing
- Privacy
- Offline availability

Support:

- Multiple voice options
- Speech rate adjustment
- Pitch adjustment where supported
- Volume controls
- Replay
- Pause and stop
- Personal pronunciation dictionaries
- Streaming playback where appropriate
- Graceful provider fallback

Investigate optional personalized voice synthesis and voice banking.

Personalized voice creation must require:

- Explicit authorization from the voice owner
- Clear consent
- Secure voice artifact storage
- Model isolation
- Deletion capability
- Abuse prevention
- Compliance with provider policies

Do not make voice cloning a prerequisite for basic communication.

If safe and properly licensed personalized voice synthesis is not feasible, retain high-quality selectable synthetic voices.

## Acceptance criteria

- Only confirmed or explicitly user-authored text is spoken.
- Playback can be stopped immediately.
- Language and pronunciation settings are respected.
- Provider failures are communicated accurately.
- Unauthorized access to personal voice artifacts is prevented.

---

# PHASE 10 — ACCESSIBILITY-FIRST PRODUCT EXPERIENCE

## Objective

Build an interface that people with speech and associated motor difficulties can comfortably use.

## Tasks

Audit the existing frontend before redesigning it.

Create a consistent and accessible design system.

The primary communication interface should prioritize:

- Large recording controls
- Clear recording states
- Original transcript
- Suggested reconstruction
- Uncertain word highlighting
- Accept
- Edit
- Reject
- Clarify
- Confirm and speak
- Replay and stop
- Quick communication
- Type instead

Implement:

- Mobile-first responsive layouts
- High contrast
- Adjustable font sizes
- Large touch targets
- Reduced-motion support
- Keyboard navigation
- Screen-reader support
- Visible focus indicators
- Accessible forms
- Appropriate ARIA semantics
- Configurable timing
- Switch-access compatibility where supported
- One-handed interaction where practical

Target WCAG 2.2 AA.

Do not rely on color alone to communicate uncertainty or errors.

Do not force users through unnecessary onboarding or complex dashboards.

Provide simple and advanced interface modes where appropriate.

Test with automated accessibility tools and manual interaction checks.

Seek feedback from consenting people with atypical speech and accessibility professionals when feasible.

## Acceptance criteria

- Core communication is keyboard accessible.
- The interface works on desktop, tablet and mobile.
- Critical controls are screen-reader understandable.
- Users can communicate without using a microphone.
- Automated accessibility checks and manual findings are documented.
- Real user accessibility needs guide design decisions.

---

# PHASE 11 — OFFLINE COMMUNICATION AND PWA

## Objective

Ensure users retain communication capabilities without reliable internet access.

## Tasks

Implement Progressive Web App functionality using appropriate Next.js-compatible technologies.

Support:

- Installable application
- Offline application shell
- Service worker
- IndexedDB storage
- Locally available communication boards
- Saved phrases
- User-authored text
- Offline-capable device TTS where available
- Connectivity indicators
- Safe synchronization
- Conflict resolution
- Local data deletion

Clearly identify which AI features require internet access.

Investigate local speech recognition only where device performance and model availability make it practical.

Do not cache sensitive recordings or transcripts without explicit authorization.

Prevent private user data from being exposed through shared caches or shared-device sessions.

## Acceptance criteria

- Previously configured basic communication features work without internet.
- Offline status is clearly communicated.
- Online-only AI features fail gracefully.
- Data synchronization avoids duplication.
- Logging out appropriately protects or removes private cached data.

---

# PHASE 12 — ADVANCED COMMUNICATION BOARD AND PARTNER MODE

## Objective

Provide effective alternatives when speech recognition is difficult or unavailable.

## Tasks

Extend the existing communication board.

Support:

- Customizable phrase categories
- Favorites
- Frequently used phrases
- Visual communication cards
- Personal vocabulary
- User-defined shortcuts
- Search
- Quick-access needs and assistance phrases
- Text-based communication
- Phrase editing and organization
- Optional user-controlled contextual phrase suggestions

Implement conversation partner mode.

Support:

- Large-display communication view
- Temporary session sharing
- QR-based joining where appropriate
- Confirmed-message-only sharing
- Revocable access
- Session expiration
- Clear sharing indicators
- User-controlled termination

Do not expose original audio, private transcripts or personal history to partners by default.

Do not claim the application can contact emergency services unless that capability is genuinely implemented and verified.

## Acceptance criteria

- Users can communicate without successful ASR.
- Communication boards work independently of cloud AI where feasible.
- Partner access requires authorization.
- Only explicitly shared and confirmed content is displayed.
- Sharing can be stopped or revoked.

---

# PHASE 13 — PRODUCTION BACKEND AND DISTRIBUTED SYSTEMS

## Objective

Make the platform reliable under concurrent usage and external provider failures.

## Tasks

Evaluate and integrate infrastructure according to demonstrated requirements.

### API layer

Implement or improve:

- Versioned REST APIs
- WebSocket endpoints
- Consistent error schemas
- Pagination
- Idempotency keys
- Request IDs
- Request size limits
- API documentation
- Input validation
- Request cancellation where supported

### Redis infrastructure

Use Redis where appropriate for:

- Distributed rate limiting
- Temporary streaming session metadata
- Background job coordination
- Suitable caching
- Distributed coordination

Avoid caching sensitive data unnecessarily.

### Background processing

Evaluate Celery, Dramatiq or an equivalent justified job system.

Use background workers for:

- Model training
- Long audio processing
- Dataset evaluation
- Audio retention cleanup
- Model artifact management
- Account data deletion
- Backup-related tasks

Implement:

- Job state tracking
- Retry policies
- Exponential backoff with jitter
- Dead-letter or failed-job handling
- Idempotent processing
- Cancellation
- Worker health checks
- Concurrency limits

### Database engineering

Improve:

- Schema integrity
- Indexes
- Query efficiency
- Connection pooling
- Transaction isolation
- Foreign key constraints
- Migration reliability
- Slow query analysis
- Backup and restoration

### Object storage

Evaluate S3-compatible private storage for audio and model artifacts.

Implement:

- Private buckets
- Scoped access
- Signed URLs where necessary
- Encryption
- Lifecycle expiration
- File ownership validation
- Deletion workflows

### Scalability

Design stateless API replicas where practical.

Separate latency-sensitive inference from long-running model training.

Implement resource-aware worker concurrency and bounded queues.

Do not introduce Kubernetes, Kafka or excessive microservices unless benchmark evidence establishes a need.

## Acceptance criteria

- Multiple API instances can operate consistently.
- Rate limits work across replicas.
- Background jobs survive appropriate restart scenarios.
- Duplicate processing is prevented or handled idempotently.
- Provider failures have bounded effects.
- Sensitive files cannot be accessed by unauthorized users.
- Load tests establish documented capacity.

---

# PHASE 14 — SECURITY, PRIVACY AND USER DATA CONTROL

## Objective

Protect users, their recordings and their communication history.

## Tasks

Create a comprehensive threat model.

Review risks involving:

- Broken access control
- Cross-user data leakage
- Authentication attacks
- Token theft
- CSRF where applicable
- XSS
- SQL injection
- SSRF
- Prompt injection
- Malicious uploads
- Path traversal
- Resource exhaustion
- Unauthorized model access
- Voice impersonation
- Session hijacking
- Dependency vulnerabilities
- Sensitive logging

Implement appropriate controls:

- Secure authentication
- Password hashing
- Short-lived access tokens
- Refresh token rotation where appropriate
- Session revocation
- Secure cookie configuration where applicable
- Role and resource-level authorization
- Strict CORS configuration
- Security headers
- TLS
- Secret management
- Distributed rate limiting
- Upload validation
- Dependency scanning
- Audit trails

Implement granular user consent for:

- Audio storage
- Session history
- Personalization
- Model adaptation
- Voice banking
- Third-party processing
- Research participation

Implement data export and deletion workflows.

Deletion must cover applicable:

- Audio
- Transcripts
- Communication history
- Personal vocabulary
- Speaker profiles
- Embeddings
- Training datasets
- Personal model adapters
- Synthetic voice artifacts
- Cached data

Document backup expiration and any unavoidable retention limitations.

Review applicable privacy and regulatory requirements before public deployment.

Never claim legal compliance solely because security features exist.

## Acceptance criteria

- Cross-user authorization tests pass.
- Sensitive data is not exposed in application logs.
- Default development credentials cannot be used in production.
- Production refuses insecure mandatory configuration.
- Consent and deletion workflows are testable.
- Critical security findings are resolved before public deployment.

---

# PHASE 15 — MLOPS AND MODEL LIFECYCLE MANAGEMENT

## Objective

Manage AI models as reproducible, versioned and observable production components.

## Tasks

Evaluate MLflow or another suitable experiment tracking system.

Implement:

- Experiment tracking
- Dataset versioning
- Model versioning
- Training configuration tracking
- Evaluation reports
- Model registry
- Model artifact management
- Reproducible training
- Model promotion criteria
- Model rollback
- Provider version tracking
- Inference performance monitoring
- Model degradation detection

Establish baseline, candidate and production model states.

Require explicit promotion criteria for new models.

Evaluate ONNX Runtime, quantization or other optimization methods when they offer measurable improvements.

Track:

- Accuracy
- Latency
- Memory utilization
- GPU utilization
- CPU utilization
- Model loading time
- Inference throughput
- Cost per successful communication session

Do not automatically retrain on unconfirmed user interactions.

Do not silently deploy new model versions that change user-visible behavior.

## Acceptance criteria

- Every evaluated model is identifiable and reproducible.
- Evaluation reports are linked to model versions.
- Regression tests prevent unsafe model promotion.
- Rollback is tested.
- Private speaker models remain isolated.
- Optimization claims are backed by measurements.

---

# PHASE 16 — OBSERVABILITY AND SITE RELIABILITY

## Objective

Make failures, bottlenecks and model behavior visible without compromising privacy.

## Tasks

Evaluate and integrate:

- OpenTelemetry
- Prometheus
- Grafana
- Structured logging
- Error tracking
- Distributed tracing

Implement dashboards for:

- API request rate
- Error rate
- P50, P95 and P99 latency
- Active streaming sessions
- WebSocket disconnections
- Queue depth
- Job failures
- Provider failures
- Database connection utilization
- CPU and memory usage
- GPU utilization where applicable
- ASR latency
- Reconstruction latency
- TTS latency
- Confirmation-gate violations
- Operational cost

Do not send raw recordings, private transcripts or sensitive personal information to monitoring services.

Implement:

- Liveness checks
- Readiness checks
- Dependency health checks
- Alerting
- Graceful shutdown
- Incident runbooks
- Recovery procedures
- Service-level objectives

Set realistic availability targets and report actual observed performance.

## Acceptance criteria

- Critical failures are observable.
- Requests can be traced across appropriate components.
- Monitoring does not expose private communication.
- Health endpoints reflect actual service readiness.
- Recovery procedures are documented and tested where feasible.

---

# PHASE 17 — COMPREHENSIVE TESTING AND QUALITY ENGINEERING

## Objective

Prove that the platform works reliably rather than simply demonstrating a happy-path prototype.

## Tasks

Build a comprehensive testing strategy covering:

### Backend testing

- Unit tests
- Integration tests
- API contract tests
- Database tests
- Authorization tests
- Provider failure tests
- Background worker tests

### Frontend testing

- Component tests
- Interaction tests
- State-machine tests
- Accessibility tests
- Responsive interface tests
- Offline functionality tests

### End-to-end testing

Use Playwright or an appropriate equivalent.

Test:

- Registration and authentication
- Microphone recording
- Audio upload
- Transcription
- Reconstruction
- Clarification
- Confirmation
- Speech playback
- Personal vocabulary
- Communication boards
- Offline communication
- Partner sharing
- Personalization
- Account export and deletion

### AI testing

Test:

- Recognition accuracy
- Meaning preservation
- Negation
- Numbers
- Named entities
- Multilingual behavior
- Uncertainty handling
- Hallucination resistance
- Prompt injection
- Model disagreement
- Poor audio quality

### Performance testing

Use Locust, k6 or equivalent tools.

Measure:

- Concurrent users
- Concurrent streaming sessions
- API throughput
- Latency percentiles
- Resource utilization
- Database performance
- Provider limitations
- Sustained workload behavior

### Reliability testing

Simulate:

- Provider outages
- Network interruptions
- Worker crashes
- Database connection failures
- Redis failures
- Duplicate requests
- Expired sessions
- Interrupted uploads
- Storage errors

Do not mock critical integration paths and describe them as real end-to-end validation.

## Acceptance criteria

- Critical workflows have automated regression tests.
- Confirmation-gate tests have zero unauthorized speech events.
- Security-critical tests pass.
- Performance reports contain actual results.
- Failed tests and environmental blockers are documented.
- No release proceeds with unresolved critical failures.

---

# PHASE 18 — CI/CD AND CLOUD DEPLOYMENT

## Objective

Create a reproducible deployment process suitable for staging and controlled production use.

## Tasks

Create GitHub Actions workflows for:

- Backend linting
- Python type checking where practical
- Backend tests
- Frontend linting
- TypeScript checking
- Frontend tests
- Production builds
- Integration testing
- Dependency vulnerability scanning
- Secret scanning
- Container image building
- Container vulnerability scanning
- Migration validation
- Deployment automation where configured

Improve Docker configurations.

Use:

- Multi-stage builds
- Non-root runtime users where appropriate
- Explicit resource limits
- Health checks
- Secure environment variables
- Minimal runtime dependencies
- Persistent storage where required

Establish environments:

- Local development
- Testing
- Staging
- Production

Evaluate affordable deployment options for:

- Frontend
- API backend
- PostgreSQL
- Redis
- Object storage
- AI inference
- GPU training when needed
- Monitoring

Configure TLS and appropriate reverse-proxy behavior for streaming.

Implement:

- Backup automation
- Restore testing
- Database migration procedures
- Deployment verification
- Rollback procedures
- Cost monitoring

Do not provision paid infrastructure or perform destructive deployment operations without explicit approval.

## Acceptance criteria

- Clean environments can reproduce the application.
- CI automatically validates important changes.
- Staging deployment passes smoke tests.
- Production secrets are not committed to the repository.
- Backup and restoration procedures are validated.
- Deployment and rollback procedures are documented.

---

# PHASE 19 — REAL USER EVALUATION AND PRODUCT VALIDATION

## Objective

Determine whether Second Voice is genuinely useful for its intended users.

## Tasks

Design an ethical, voluntary pilot evaluation with appropriate consent and privacy safeguards.

Where possible, involve:

- People with dysarthria
- People with other atypical speech patterns
- Speech-language professionals
- Accessibility specialists
- Communication partners with participant consent

Evaluate ordinary communication scenarios.

Examples:

- Expressing everyday needs
- Communicating preferences
- Asking questions
- Sharing information
- Clarifying misunderstood messages
- Using the application without speech recognition
- Using the application in noisy environments
- Using the application with interrupted connectivity

Measure:

- Communication task completion
- Time to communicate
- Recognition accuracy
- Correction effort
- Number of clarification interactions
- Meaning preservation
- User satisfaction
- Accessibility barriers
- User control
- Reliability

Compare results against suitable baselines.

Do not interpret engineering benchmarks as evidence of clinical effectiveness.

Do not fabricate participant feedback or claim real-world validation if participants are unavailable.

Use findings to prioritize improvements.

## Acceptance criteria

- Evaluation methodology is documented.
- Participant consent and privacy are respected.
- Actual observations are separated from assumptions.
- Known limitations are prominently documented.
- Product readiness claims reflect available evidence.

---

# PHASE 20 — DOCUMENTATION, PORTFOLIO AND RELEASE

## Objective

Prepare Second Voice for maintainable development, transparent public presentation and technical interviews.

## Tasks

Create or update:

- README.md
- Architecture diagrams
- System design documentation
- API documentation
- Database ER diagrams
- Setup instructions
- Deployment instructions
- Security documentation
- Privacy documentation
- Model cards
- Dataset cards
- Evaluation reports
- Benchmark reports
- Accessibility documentation
- Troubleshooting guide
- Developer contribution guide
- Architecture decision records
- Incident runbooks
- Known limitations
- Release notes
- Demo script

Create a clear demonstration showing:

1. Original speech input.
2. Real speech recognition.
3. Evidence-based reconstruction.
4. Uncertainty and clarification.
5. User confirmation.
6. Synthetic speech output.
7. Personalized recognition when validated.
8. Offline communication fallback.
9. Production infrastructure and monitoring.
10. Measured benchmark results.

Prepare resume bullet points based only on completed and verified implementations.

Do not invent user counts, accuracy improvements, availability figures or performance metrics.

---

# FINAL PRODUCTION READINESS TARGETS

Treat these as initial engineering targets, not guaranteed results:

- Demonstrable improvement over baseline speech recognition where personalization is effective.
- Zero unauthorized TTS events in confirmation-gate tests.
- Initial partial transcript latency target below one second under documented conditions.
- Final transcription target below three seconds for suitable short utterances under documented conditions.
- Initial load test target of 50 concurrent streaming sessions.
- Critical module test coverage target of at least 90%.
- WCAG 2.2 AA accessibility target.
- Pilot availability objective of 99.9%, subject to measured infrastructure capabilities.
- Documented recovery and rollback procedures.
- No unresolved critical security vulnerabilities.
- Reproducible AI evaluation.
- Transparent privacy and consent controls.

If targets cannot be achieved, report the actual results, bottlenecks and improvement options.

Never manipulate benchmarks to satisfy targets.

# IMPLEMENTATION WORKFLOW

Work incrementally.

For each phase:

1. Inspect the existing implementation.
2. Identify reusable components.
3. Define requirements and acceptance criteria.
4. Explain architectural decisions and alternatives.
5. Create a detailed implementation plan.
6. Implement in small coherent changes.
7. Add necessary database migrations.
8. Add unit and integration tests.
9. Run available tests.
10. Run formatting, linting and type checks.
11. Evaluate security and accessibility implications.
12. Update documentation.
13. Record actual test and benchmark results.
14. Document unresolved limitations.
15. Update the implementation status tracker.

Do not rewrite unrelated working modules.

Do not delete existing features without documenting the reason and providing a migration strategy.

Do not commit secrets, private recordings, restricted datasets or private model weights.

Do not automatically push to the main branch or deploy changes without authorization.

# PHASE STATUS TRACKER

Maintain docs/v3/implementation-status.md with:

- Phase number
- Phase name
- Priority
- Dependencies
- Status
- Completed tasks
- Remaining tasks
- Changed files
- Test results
- Benchmark results
- Known limitations
- Blocking issues
- Acceptance criteria status

Use explicit statuses:

- NOT STARTED
- IN PROGRESS
- IMPLEMENTED
- VERIFIED
- BLOCKED
- DEFERRED

A feature is not VERIFIED merely because its code exists.

# REQUIRED REPORT AFTER EACH PHASE

Provide:

1. Phase objective.
2. Existing implementation findings.
3. Architecture decisions.
4. Features implemented.
5. Files created or modified.
6. Database changes.
7. Tests executed.
8. Actual test results.
9. Performance and AI evaluation results where applicable.
10. Security and accessibility considerations.
11. Known limitations and blockers.
12. Acceptance criteria completion.
13. Recommended next phase.

# FIRST ACTION

Begin with Phase 0.

Perform a comprehensive repository audit, establish the baseline and create the required planning documents.

Do not attempt to implement the entire 21-phase roadmap in one large change.

After establishing the baseline, proceed through independently testable phases in dependency order. Prioritize communication safety, genuine atypical-speech usefulness and reliable core workflows over optional advanced features.

The final objective is a demonstrably reliable, accessible, privacy-conscious and technically advanced assistive communication platform that can be evaluated by real users and presented confidently in AI, backend, software engineering and full-stack technical interviews.  # PERSISTENT PROJECT INSTRUCTIONS AND DEVELOPMENT ROADMAP

Before beginning any implementation, convert the complete Second Voice 3.0 master prompt provided above into a persistent, structured development framework inside this repository.

The objective is to ensure that every future Codex session can understand the project vision, architecture, engineering rules, implementation requirements, completed work and remaining tasks without requiring me to provide the entire master prompt again.

## STEP 1 — Inspect the existing repository

- Inspect the existing repository structure and documentation.
- Locate any existing AGENTS.md files.
- Understand the current architecture and previously implemented features.
- Preserve existing valid instructions and documentation.
- Do not delete or overwrite important historical project information.
- Avoid creating duplicate documentation unnecessarily.

## STEP 2 — Create persistent documentation

Create a dedicated `docs/v3/` directory.

Organize the complete master prompt into the following files:

### docs/v3/master-prompt.md

Store the complete original master prompt without losing any requirements, features, constraints or acceptance criteria.

### docs/v3/README.md

Create a documentation index explaining the purpose of every document and the recommended reading order.

### docs/v3/product-vision.md

Document:

- Product objectives
- Intended users
- Real-world communication problems
- Core user journeys
- Functional requirements
- Non-functional requirements
- Accessibility requirements
- Product limitations
- Long-term product direction

### docs/v3/implementation-roadmap.md

Create a comprehensive, dependency-aware implementation roadmap covering all 21 phases from Phase 0 through Phase 20.

For every phase, include:

- Phase objective
- Priority
- Prerequisites
- Dependencies
- Existing components to reuse
- Features to implement
- Technical requirements
- Implementation tasks and subtasks
- Recommended technologies
- Expected deliverables
- Testing requirements
- Security considerations
- Accessibility considerations
- Acceptance criteria
- Potential risks
- External dependencies and blockers

Do not omit any requirements from the master prompt.

Clearly distinguish mandatory production requirements, experimental research features and optional enhancements.

### docs/v3/implementation-status.md

Create a living implementation tracker.

Track each phase and major feature using the following statuses:

- NOT STARTED
- IN PROGRESS
- IMPLEMENTED
- VERIFIED
- BLOCKED
- DEFERRED

For each phase, maintain:

- Completed tasks
- Remaining tasks
- Current status
- Dependencies
- Files created or modified
- Tests executed
- Actual test results
- Benchmark results
- Known limitations
- Blocking issues
- Next recommended action

Never mark a feature as verified unless its acceptance criteria have actually been satisfied.

### Additional documentation

Create the following documents as appropriate:

- docs/v3/system-design.md
- docs/v3/repository-audit.md
- docs/v3/technical-debt.md
- docs/v3/acceptance-criteria.md
- docs/v3/ai-research-plan.md
- docs/v3/security-threat-model.md
- docs/v3/baseline-evaluation.md
- docs/v3/testing-strategy.md
- docs/v3/deployment-strategy.md
- docs/v3/build-log.md

Do not invent audit findings or benchmark results before conducting the actual audit and evaluation.

Use clearly labelled pending sections when evidence is not yet available.

### Phase-specific documentation

Create a `docs/v3/phases/` directory.

Maintain a dedicated implementation document for each phase.

Each phase document must contain an actionable implementation plan, dependencies, acceptance criteria, testing strategy and actual implementation findings.

### Architecture decision records

Create a `docs/v3/decisions/` directory.

Record significant technical decisions with:

- Context
- Problem
- Alternatives considered
- Selected approach
- Justification
- Trade-offs
- Consequences

## STEP 3 — Create or update the root AGENTS.md

Create or update the repository-level `AGENTS.md` file.

This is the permanent engineering instruction file for all future coding agents working on Second Voice.

Keep AGENTS.md concise, actionable and focused on durable instructions. Do not unnecessarily duplicate the entire roadmap inside it.

AGENTS.md must contain:

### Project context

- What Second Voice is.
- Who its intended users are.
- The current technology stack.
- The overall Second Voice 3.0 objective.

### Mandatory documentation references

For tasks related to Second Voice 3.0, instruct future agents to read the relevant sections of:

- docs/v3/README.md
- docs/v3/product-vision.md
- docs/v3/implementation-roadmap.md
- docs/v3/implementation-status.md
- docs/v3/system-design.md
- docs/v3/acceptance-criteria.md
- Relevant phase documentation
- Relevant architecture decision records

Use docs/v3/master-prompt.md as the complete original specification whenever requirements need clarification.

### Permanent engineering rules

- Preserve working functionality.
- Understand existing implementations before modifying them.
- Follow the approved architectural direction.
- Prefer maintainable and testable solutions.
- Avoid unnecessary architectural complexity.
- Avoid duplicate implementations.
- Verify external dependencies and model capabilities using reliable documentation.
- Use appropriate typing, validation and error handling.
- Maintain backward compatibility where practical.
- Create database migrations when required.
- Never commit credentials, private recordings or restricted datasets.
- Never fabricate implementation progress or test results.

### Mandatory AI safety rules

- Never silently change a user's intended meaning.
- Never allow unconfirmed AI-reconstructed text to reach speech output.
- Preserve original evidence during its authorized retention period.
- Never represent AI-generated assumptions as acoustic evidence.
- Clearly distinguish uncertain, reconstructed and confirmed text.
- Never train on recordings without explicit consent.
- Respect data deletion and retention requirements.
- Never claim clinical effectiveness without appropriate validation.
- Clearly distinguish real inference from mocks and development fallbacks.

### Implementation workflow

For every substantial development task:

1. Read the relevant repository instructions and documentation.
2. Inspect the existing implementation.
3. Identify current progress and dependencies.
4. Define the implementation scope.
5. Establish acceptance criteria.
6. Implement the requested changes.
7. Add appropriate tests.
8. Run relevant tests and validation commands.
9. Fix regressions introduced by the changes.
10. Update relevant documentation and implementation status.
11. Report actual results, limitations and blockers.

### Testing requirements

Require appropriate:

- Unit testing
- Integration testing
- End-to-end testing
- Regression testing
- AI evaluation
- Security testing
- Accessibility testing
- Performance testing

The depth of testing must be proportional to the scope and risk of the change.

Never describe mocked tests as real model validation.

### Progress tracking

After each significant implementation task, update:

- docs/v3/implementation-status.md
- The relevant phase document
- docs/v3/build-log.md
- Relevant architecture and evaluation documents

Document actual changes and results rather than generic summaries.

### Session continuity

When starting a new development session:

- Read AGENTS.md.
- Inspect the current Git status.
- Read the implementation status tracker.
- Identify completed and incomplete work.
- Read relevant previous implementation findings.
- Continue from the appropriate phase without repeating completed work unnecessarily.

Do not automatically start unrelated phases or expand the approved task scope.

### Git and deployment rules

- Preserve existing uncommitted user changes.
- Avoid destructive Git operations.
- Do not overwrite unrelated files.
- Keep changes logically organized.
- Do not automatically push to the main branch.
- Do not deploy to production without authorization.
- Do not provision paid infrastructure without approval.

## STEP 4 — Verify the documentation framework

After creating the documentation:

- Verify that all referenced files and paths exist.
- Verify that all 21 phases are represented.
- Verify that no requirements from the original master prompt are missing.
- Verify that AGENTS.md links to the appropriate documentation.
- Verify that instructions are consistent across files.
- Remove unnecessary duplication while preserving requirements.
- Report any unresolved contradictions or architectural questions.

## STEP 5 — Begin Phase 0

Once the persistent documentation framework is established, begin Phase 0: Complete Repository Audit.

Conduct the repository audit, run available tests, verify current integrations and establish reproducible baseline results.

Update the documentation using actual findings.

Do not begin major feature implementation during the documentation setup and repository audit unless it is explicitly necessary to establish the baseline.

## FINAL OUTPUT

Provide a summary containing:

- Files created
- Files updated
- Documentation structure
- Permanent rules added to AGENTS.md
- Roadmap organization
- Current repository findings
- Actual tests executed and results
- Unresolved blockers
- Phase 0 progress
- Recommended next implementation phase

The entire documentation framework must be usable by future Codex sessions as the persistent source of truth for Second Voice 3.0 development.  ## Resource and Token Efficiency Rules

- Use the existing documentation as persistent project context.
- Read the documentation index, current implementation status and relevant phase requirements before substantial work.
- Load only the source files and detailed documentation relevant to the current task.
- Do not repeatedly audit the entire repository unless explicitly required.
- Do not implement unrelated features.
- Avoid unnecessary tool calls, repeated file reads and redundant searches.
- Prefer focused, incremental changes over large uncontrolled rewrites.
- Run targeted tests during development and appropriate full regression tests before integration.
- Keep implementation reports concise but technically complete.
- Reuse existing architectural decisions unless new evidence requires revisiting them.
- Maintain accurate implementation status so future sessions do not repeat completed work.
- Document blockers instead of repeatedly attempting the same unsuccessful operation.
- Maintain engineering quality, accessibility, privacy and AI safety even when optimizing resource usage.
- Do not skip necessary security or correctness checks to reduce token consumption.  Treat all three sections above as a unified project specification for Second Voice 3.0.

For this initial task:

1. Inspect the existing repository and preserve all working functionality.
2. Store the complete master specification in docs/v3/master-prompt.md.
3. Create the detailed, dependency-aware implementation roadmap and phase-specific documentation.
4. Create or update the root AGENTS.md with all permanent engineering, AI safety, security, development workflow and resource-efficiency rules.
5. Create the persistent implementation status tracker.
6. Verify that no requirements from the three prompts have been omitted.
7. Begin Phase 0: Repository Audit and Baseline Evaluation.
8. Run the relevant existing tests and document actual findings.

Do not begin Phase 1 or subsequent feature implementation during this task.

Avoid unnecessary file duplication, excessive documentation, redundant repository scans and unnecessary token consumption.

At the end, provide a concise report of the files created or modified, actual test results, current project status, blockers and the recommended next action.

All future development must follow AGENTS.md and the relevant docs/v3/ documentation.