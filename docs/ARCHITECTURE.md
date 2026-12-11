
# HireIQ AI Engine
# System Architecture and Technical Design

Organization: Arah Infotech
Module: Interview Intelligence
Version: 1.0.0
Last Updated: 10 December 2026

---

## 1. Architecture Overview

HireIQ AI Engine follows a modular, API-first,
multi-provider AI architecture designed to support
intelligent interview generation.

The architecture combines:

- Cloud-based large language models.
- Local semantic embedding models.
- Deterministic Python validation.
- Intelligent model routing.
- Provider fallback mechanisms.
- Hybrid quality assessment.
- Conditional question correction.
- Structured API communication.

The AI Engine operates independently of the
HireIQ frontend and application database.

---

## 2. Architectural Objectives

The primary architectural objectives are:

1. Generate context-aware interview questions.
2. Maintain consistent difficulty distributions.
3. Support recruiter-defined interview configurations.
4. Reduce dependency on a single AI provider.
5. Detect duplicate and overlapping questions.
6. Identify technical and structural quality issues.
7. Correct eligible low-quality AI questions.
8. Preserve recruiter-provided content.
9. Optimize API latency and token consumption.
10. Enable independent backend integration.
11. Maintain clear separation of responsibilities.
12. Support future AI capability expansion.

---

## 3. High-Level Architecture

    +------------------------------------------+
    |             HireIQ Frontend              |
    +------------------------------------------+
                        |
                        v
    +------------------------------------------+
    |              HireIQ Backend             |
    | Authentication | Database | Business Logic|
    +------------------------------------------+
                        |
                 REST API / JSON
                        |
                        v
    +------------------------------------------+
    |             FastAPI Gateway              |
    | Authentication | Schema Validation       |
    +------------------------------------------+
                        |
                        v
    +------------------------------------------+
    |       Interview Intelligence Pipeline    |
    +------------------------------------------+
          |             |              |
          v             v              v
    +-----------+ +-----------+ +--------------+
    | AI Model  | | Semantic  | | Deterministic|
    | Routing   | | Engine    | | Validation   |
    +-----------+ +-----------+ +--------------+
          |             |
          v             v
    +-----------+ +-----------+
    | Gemini    | | BGE-M3    |
    | Groq      | | Local CPU |
    +-----------+ +-----------+
          |             |              |
          +-------------+--------------+
                        |
                        v
    +------------------------------------------+
    |         Hybrid Quality Intelligence      |
    +------------------------------------------+
                        |
                        v
    +------------------------------------------+
    |      Conditional Intelligent Correction  |
    +------------------------------------------+
                        |
                        v
    +------------------------------------------+
    |       Final Validation and Response      |
    +------------------------------------------+
                        |
                        v
    +------------------------------------------+
    |      Backend Persistence and Approval    |
    +------------------------------------------+

---

## 4. Architectural Layers

### Layer 1: API Gateway

Responsibilities:

- Receive backend requests.
- Authenticate internal service clients.
- Validate request payloads.
- Route requests to appropriate AI services.
- Return structured responses.
- Handle API-level errors.

Primary components:

- app/main.py
- app/routes/interview.py
- app/schemas/api.py
- app/schemas/interview.py
- app/core/service_auth.py

### Layer 2: Interview Intelligence

Responsibilities:

- Difficulty planning.
- Question generation.
- Mandatory question inclusion.
- Personalized question inclusion.
- Reference answer generation.
- Question regeneration.
- Duplicate detection.
- Interview pipeline orchestration.

Primary components:

- difficulty_manager.py
- question_generator.py
- custom_questions.py
- reference_answers.py
- question_regenerator.py
- duplicate_detector.py
- interview_pipeline.py

### Layer 3: AI Infrastructure

Responsibilities:

- Task-based model selection.
- Provider communication.
- API credential management.
- Round-robin key selection.
- Retry handling.
- Provider fallback.
- Provider health monitoring.
- Structured response validation.

Primary components:

- model_router.py
- key_manager.py
- round_robin.py
- rate_limiter.py
- fallback_manager.py
- health_monitor.py
- validator.py

### Layer 4: Semantic Intelligence

Responsibilities:

- Text embedding generation.
- Semantic similarity calculation.
- Duplicate detection support.
- Resume and job description relevance screening.
- Domain alignment screening.
- Request-scoped embedding caching.

Primary components:

- embedding_service.py
- semantic_validator.py
- duplicate_detector.py

### Layer 5: Quality Intelligence

Responsibilities:

- Deterministic question screening.
- Semantic relevance assessment.
- LLM-based technical assessment.
- Weighted quality scoring.
- Assessment conflict detection.
- Correction eligibility determination.
- Final quality reassessment.

Primary components:

- quality_validator.py
- semantic_validator.py
- technical_validator.py
- hybrid_quality_validator.py

### Layer 6: Intelligent Correction

Responsibilities:

- Identify eligible AI-generated questions.
- Select appropriate correction strategies.
- Preserve immutable metadata.
- Generate targeted corrections.
- Revalidate corrected content.
- Reject unsafe or incomplete corrections.
- Roll back unacceptable changes.

Primary component:

- question_corrector.py

---

## 5. AI Model Architecture

### 5.1 Gemini

Configured model:

    gemini-3.6-flash

Primary responsibilities:

- Hard interview question generation.
- Custom question generation.
- Reference answer generation.
- Automatic difficulty recommendations.
- Technical quality assessment.
- Intelligent question correction.

Gemini is the primary provider for tasks requiring
more detailed reasoning and technical assessment.

Its selection is based on development observations,
not a comprehensive model accuracy benchmark.

### 5.2 Groq

Configured model:

    openai/gpt-oss-20b

Primary responsibilities:

- Easy interview question generation.
- Medium interview question generation.
- Selected summarization tasks.
- Fallback for supported AI tasks.

Groq is used to reduce generation latency.

Technical assessments produced through Groq fallback
remain advisory and cannot independently authorize
automatic quality correction acceptance.

### 5.3 BGE-M3

Configured model:

    BAAI/bge-m3

Execution device:

    CPU

Embedding dimensions:

    1024

Primary responsibilities:

- Semantic similarity calculation.
- Semantic duplicate detection.
- Resume alignment screening.
- Job description alignment screening.
- Interview domain alignment screening.

The embedding model executes locally after loading
its model weights.

Initial model retrieval may require internet access.

---

## 6. Task-Based Model Routing

The model router selects a provider according to
the requested AI task.

| Task | Primary Provider |
|------|------------------|
| Easy questions | Groq |
| Medium questions | Groq |
| Hard questions | Gemini |
| Custom questions | Gemini |
| Reference answers | Gemini |
| Difficulty recommendation | Gemini |
| Technical quality assessment | Gemini |
| Question correction | Gemini |

Question correction uses the custom question
generation routing configuration.

The shared router also contains task configurations
for Document Intelligence operations.

These configurations do not establish completion of
the separate Document Intelligence workstream.

### Routing Workflow

    AI Task
       |
       v
    Task Configuration
       |
       v
    Primary Provider Selection
       |
       v
    Available Authorized API Key
       |
       v
    Provider Request
       |
       +-- Success --> Response Validation
       |
       +-- Failure --> Retry / Fallback Policy
                              |
                              v
                       Secondary Provider
                              |
                              v
                       Structured Result

---

## 7. API Credential Management

The engine supports multiple authorized credentials
for Gemini and Groq.

Current configuration supports:

- Up to three Gemini API keys.
- Up to three Groq API keys.
- Round-robin credential selection.
- Credential availability tracking.
- Temporary cooldown management.
- Invalid credential disabling.
- Provider health statistics.

Credentials are loaded from environment variables.

The key manager does not intentionally expose
credential values through status responses or logs.

Multiple credentials must only be used within
authorized provider usage policies.

Credential rotation must not be used to bypass
provider quotas or billing restrictions.

Provider-wide cooldowns are applied where appropriate.

---

## 8. Provider Fallback Architecture

The fallback manager coordinates:

- Provider selection.
- Available credential selection.
- Provider request execution.
- Structured response validation.
- Bounded retry attempts.
- Secondary provider fallback.

### Failure Handling

| Failure | Handling Strategy |
|---------|-------------------|
| Invalid credentials | Disable affected credential |
| Rate limiting | Apply appropriate cooldown |
| Temporary server failure | Retry or provider fallback |
| Request timeout | Bounded retry or fallback |
| Invalid JSON response | Reject and retry or fallback |
| Schema validation failure | Reject invalid response |
| No available credentials | Return structured failure |

Retry behavior depends on the actual failure type.

Current default configuration:

    MAX_RETRIES=2
    REQUEST_TIMEOUT=60
    KEY_COOLDOWN_SECONDS=60

Provider retry and cooldown state is maintained
within the running process.

Distributed coordination is not currently implemented.

---

## 9. Interview Generation Workflow

### Stage 1: Input Validation

Validate:

- Candidate context.
- Resume summary.
- Job description summary.
- Interview configuration.
- Domain definitions.
- Difficulty distributions.
- Mandatory questions.
- Personalized questions.
- Recruiter preferences.

Invalid requests are rejected before processing.

### Stage 2: Difficulty Planning

Supported modes:

- Manual.
- Automatic.
- Hybrid.

Manual mode uses recruiter-defined counts.

Automatic mode requests an AI-assisted distribution
based on job requirements and interview context.

Hybrid mode preserves recruiter-defined minimum
difficulty allocations.

A deterministic fallback distribution is available
when AI-assisted planning fails.

### Stage 3: Question Generation

The generator:

- Calculates required AI question counts.
- Preserves mandatory recruiter questions.
- Includes selected personalized questions.
- Generates questions by domain and difficulty.
- Uses structured generation prompts.
- Validates generated question metadata.
- Checks configured exclusions.
- Verifies final question counts.

AI-generated questions are processed in bounded
batches to improve output consistency.

### Stage 4: Duplicate Detection

The duplicate detector identifies:

- Exact duplicates.
- Potential semantic duplicates.
- High semantic overlap.
- Related questions.

Eligible exact duplicates may be regenerated
automatically.

Semantic overlap alone is treated as a review signal.

Recruiter-provided questions remain protected.

### Stage 5: Reference Answer Enrichment

The engine generates missing reference answers
and evaluation criteria where requested.

Existing recruiter-provided reference answers are
preserved unless an explicit supported operation
requests replacement.

### Stage 6: Hybrid Quality Assessment

All questions are assessed through the three-layer
quality validation architecture.

The combined report determines whether questions
should be retained, reviewed or considered for
targeted correction.

### Stage 7: Intelligent Correction

Eligible low-quality AI questions may be corrected.

The integrated pipeline currently limits automatic
quality correction to one question per request.

### Stage 8: Final Quality Reassessment

When a correction is applied, the complete question
set undergoes final quality reassessment.

Unacceptable corrections are rolled back.

### Stage 9: Final Integrity Validation

The pipeline verifies:

- Total question count.
- AI and recruiter question counts.
- Difficulty distribution.
- Domain distribution.
- Protected question integrity.
- Duplicate analysis.
- Reference answer coverage.

### Stage 10: Structured Response

The engine returns:

- Generated questions.
- Reference answers.
- Difficulty information.
- Duplicate reports.
- Quality assessment reports.
- Correction information.
- Provider information.
- Processing metrics.
- Warnings and errors.
- Recruiter approval requirements.

---

## 10. Interview Difficulty Architecture

### Difficulty Levels

Easy:

- Fundamental concepts.
- Basic technical understanding.
- Short explanations.

Medium:

- Applied knowledge.
- Practical problem solving.
- Moderate technical reasoning.

Hard:

- Advanced technical concepts.
- Complex scenarios.
- Architectural reasoning.
- Deeper problem-solving requirements.

### Default Duration Estimates

| Difficulty | Duration |
|------------|----------|
| Easy | 2 minutes |
| Medium | 4 minutes |
| Hard | 6 minutes |

Duration estimates are provisional.

The technical quality assessment may identify
questions that exceed their allocated time.

ATS compatibility and candidate-job relevance
scores are not treated as direct measures of
candidate technical ability.

---

## 11. Prompt Engineering Architecture

Question generation prompts incorporate:

- Candidate resume summary.
- Job description summary.
- Relevant candidate skills.
- Required job skills.
- Interview domain.
- Difficulty level.
- Required question count.
- Existing interview questions.
- Recruiter preferences.
- Language requirements.
- Excluded topics.

Prompt instructions require:

- Structured JSON output.
- Relevant technical questions.
- Appropriate difficulty.
- Self-contained question context.
- Accurate reference answers.
- Consistent metadata.
- Non-discriminatory question content.
- Avoidance of invented candidate experience.

Resume and job description content are treated
as untrusted input data rather than instructions.

Prompt-level safeguards reduce certain risks but
do not guarantee complete prompt injection resistance.

---

## 12. Semantic Duplicate Detection

The duplicate detection architecture combines
deterministic text normalization with semantic
embedding similarity.

### Similarity Thresholds

| Classification | Threshold |
|----------------|-----------|
| Potential duplicate | 0.95 |
| High overlap | 0.85 |
| Related | 0.75 |

Cosine similarity is used for semantic comparison.

Exact text duplicates are detected separately.

### Decision Rules

- Exact eligible AI duplicates may be regenerated.
- Potential semantic duplicates require review.
- High-overlap questions require contextual review.
- Related questions may be retained.
- Protected questions must not be automatically replaced.

If the embedding model becomes unavailable,
deterministic duplicate detection remains available.

The thresholds are provisional and have not been
calibrated against a representative interview dataset.

---

## 13. Three-Layer Quality Architecture

    Generated Interview Questions
                  |
                  v
    +--------------------------------+
    | Layer 1: Deterministic Checks  |
    | Python Rules                   |
    +--------------------------------+
                  |
                  v
    +--------------------------------+
    | Layer 2: Semantic Validation   |
    | BGE-M3 Embeddings              |
    +--------------------------------+
                  |
                  v
    +--------------------------------+
    | Layer 3: Technical Assessment  |
    | Gemini / Provider Fallback     |
    +--------------------------------+
                  |
                  v
    +--------------------------------+
    | Hybrid Quality Aggregation     |
    | Scores | Issues | Conflicts    |
    +--------------------------------+
                  |
                  v
    Retain / Review / Correct

### Layer 1: Deterministic Validation

Screens for structural issues including:

- Missing question context.
- Missing reference answers.
- Excessive question complexity.
- Potential time feasibility problems.
- Incomplete question content.
- Other configured structural rule violations.

This layer does not independently verify technical
correctness.

### Layer 2: Semantic Validation

Evaluates question alignment with:

- Job description.
- Interview domain.
- Candidate resume.

Semantic relevance weights:

| Context | Weight |
|---------|--------|
| Job description | 45% |
| Interview domain | 35% |
| Candidate resume | 20% |

Provisional similarity classifications:

| Classification | Weighted Similarity |
|----------------|---------------------|
| Strong | 0.75 or above |
| Moderate | 0.60 to below 0.75 |
| Weak | Below 0.60 |

Semantic results are advisory.

A low semantic similarity score alone must not
trigger automatic question correction.

### Layer 3: Technical Assessment

The technical validator uses a separate LLM
assessment request to examine:

- Technical correctness.
- Reference answer accuracy.
- Job relevance.
- Difficulty alignment.
- Domain alignment.
- Question clarity.
- Time feasibility.
- Fairness.

Technical assessment is performed in batches
of up to three questions.

A separate assessment request does not guarantee
independence from generation model biases.

Technical verdicts include:

- appears_correct
- partially_correct
- incorrect
- uncertain
- not_assessed

Technical assessments remain AI-generated judgments,
not independently verified facts.

---

## 14. Hybrid Quality Scoring

The hybrid validator combines the outputs of the
three validation layers.

### Quality Dimensions

| Dimension | Weight |
|-----------|--------|
| Technical accuracy | 25% |
| Relevance | 20% |
| Difficulty alignment | 15% |
| Domain alignment | 10% |
| Clarity | 15% |
| Time feasibility | 10% |
| Fairness | 5% |

The weighted quality score is calculated from
the LLM-assessed dimension scores.

    Quality Score =
        Technical Accuracy * 0.25
      + Relevance * 0.20
      + Difficulty Alignment * 0.15
      + Domain Alignment * 0.10
      + Clarity * 0.15
      + Time Feasibility * 0.10
      + Fairness * 0.05

When technical accuracy is not assessed, applicable
weights are renormalized.

Deterministic and semantic findings contribute
additional issues, conflicts and decision safeguards.

They are not directly averaged into the LLM score.

### Provisional Score Thresholds

| Score | Initial Interpretation |
|-------|------------------------|
| 85-100 | Quality screening passed |
| 70-84.99 | Review required |
| Below 70 | Correction may be required |

These thresholds are not sufficient by themselves
to determine the final question status.

Critical issues, high-severity issues, incomplete
validation and assessment conflicts may override
the numerical score.

### Conflict Detection

The hybrid validator identifies inconsistencies
such as:

- Weak semantic alignment with high LLM relevance.
- Deterministic structural issues with a passing
  technical assessment.
- Unexplained low dimension scores.
- Inconsistent weighted score calculations.

Conflicting signals are preserved for recruiter review.

---

## 15. Intelligent Question Correction

The correction engine supports two strategies.

### Strategy 1: Reference Answer Correction

Used when actionable issues are limited to
technical accuracy.

The original question remains unchanged.

Eligible editable fields include:

- Reference answer.
- Expected keywords.
- Evaluation criteria.

### Strategy 2: Question and Answer Correction

Used when actionable issues require changes to
question clarity, structure or other content.

The correction model returns editable content.

Python preserves immutable metadata.

### Immutable Metadata

- Domain.
- Difficulty.
- Category.
- Source.
- Mandatory status.
- Estimated time.

### Correction Workflow

    Hybrid Quality Report
             |
             v
    Eligibility Verification
             |
             v
    Correction Strategy Selection
             |
             v
    AI-Generated Editable Content
             |
             v
    Python Metadata Reconstruction
             |
             v
    Structural Validation
             |
             v
    Duplicate Validation
             |
             v
    Hybrid Quality Reassessment
             |
             v
    Acceptance / Rejection
             |
             v
    Final Interview-Level Validation

---

## 16. Correction Safety Mechanisms

Automatic correction is restricted to eligible
AI-generated, non-mandatory questions.

The correction engine protects against:

- Modification of recruiter questions.
- Modification of immutable metadata.
- Invalid question counts.
- Exact and potential semantic duplicates.
- Missing required reference answers.
- Incomplete quality validation.
- Critical unresolved issues.
- Low or missing assessment confidence.
- Fallback-only technical assessments.
- Mixed-provider technical assessments.
- Insufficient quality improvement.

Current correction acceptance settings:

    Minimum accepted quality score: 85
    Minimum quality score improvement: 5
    Maximum attempts per question: 2
    Integrated corrections per request: 1

Correction acceptance requires a qualifying
Gemini-based technical assessment.

Medium or high assessment confidence is required.

Final reassessment must confirm that the corrected
question remains acceptable.

If final acceptance fails, the original question
set is restored.

All corrected questions remain subject to
recruiter review.

---

## 17. Embedding Cache Architecture

The engine uses a request-scoped embedding cache
to reduce repeated local model computation.

### Cache Workflow

    Text Input
        |
        v
    SHA-256 Cache Key
        |
        v
    Request Cache Lookup
        |
        +-- Hit --> Reuse Existing Embedding
        |
        +-- Miss --> BGE-M3 Encoding
                          |
                          v
                    Store Embedding

Cache keys incorporate:

- Exact input text.
- Embedding model configuration.
- Execution device.
- Normalization setting.

The cache supports:

- Duplicate input elimination.
- Request-local embedding reuse.
- Bounded cache capacity.
- Least recently used eviction.
- Nested request scope reuse.
- Request completion cleanup.

Current maximum cache capacity:

    256 embeddings per request scope

The cache is not a persistent candidate database.

The embedding model itself remains loaded in memory
for reuse within the running process.

### Observed Cache Performance

During the final two-question live benchmark:

| Metric | Result |
|--------|--------|
| Text embeddings requested | 9 |
| Text embeddings computed | 5 |
| Cache hits | 4 |
| Computation savings | 44.44% |

The measured savings refer to embedding computations,
not total application latency or API token savings.

Production concurrency and cache isolation under
representative parallel workloads remain unverified.

---

## 18. Performance Optimization

Implemented optimization mechanisms include:

- Groq routing for easy and medium questions.
- Batched question generation.
- Batched technical assessment.
- Compact structured assessment prompts.
- Bounded provider retries.
- Conditional correction.
- Python-controlled immutable metadata.
- Request-scoped embedding caching.
- Lazy embedding model initialization.
- Reuse of the loaded embedding model.

### Technical Assessment Optimization

An optimized assessment prompt was compared
against an earlier two-question baseline.

| Metric | Original | Optimized |
|--------|----------|-----------|
| Latency | 56.91s | 24.25s |
| Reported tokens | 6036 | 5113 |

Observed latency reduction:

    57.39%

Observed token reduction:

    15.29%

These results represent a small development benchmark.

They do not establish general performance or
accuracy improvements across all interview workloads.

### Final Integrated Benchmark

| Metric | Observed Result |
|--------|-----------------|
| Questions generated | 2 |
| End-to-end latency | 18.37s |
| Reported pipeline tokens | 7874 |
| AI-assessed quality score | 94.12/100 |
| Embedding computation savings | 44.44% |
| Final status | review_required |

No automatic correction was required in this run.

---

## 19. Security Architecture

### Internal Service Authentication

Protected interview endpoints require an internal
service API key.

Authentication uses the X-API-Key header.

The key is validated using constant-time comparison.

### Credential Protection

- Credentials are stored in environment variables.
- Actual environment files are excluded from Git.
- Provider secrets are represented using SecretStr.
- Credential logging is disabled.
- Provider error handling avoids exposing raw secrets.

These controls do not replace a complete security audit.

### Candidate Data Protection

The AI Engine returns internal interview information
to the authorized backend.

The backend must prevent candidate access to:

- Reference answers.
- Evaluation criteria.
- Expected keywords.
- Quality reports.
- Internal correction history.
- Provider credentials.

### Deployment Security

Production deployment should implement:

- HTTPS.
- Private service networking.
- Secret management.
- Access control.
- Request size restrictions.
- Appropriate rate limits.
- Data retention policies.
- Security monitoring.

Tenant isolation and individual user authorization
remain backend responsibilities.

---

## 20. Interview Lifecycle Architecture

The backend owns authoritative interview state.

    draft
      |
      v
    pending_approval
      |
      v
    approved
      |
      v
    locked

An approved interview can be reopened for review.

A locked interview must not be modified.

The AI Engine includes stateless approval utilities
for integration reference.

These utilities support:

- Approval readiness checks.
- Status transition validation.
- Question integrity hashing.
- Configuration integrity hashing.
- Interview locking validation.
- Candidate-safe question projection.

The backend must implement actual persistence,
authorization and atomic state transitions.

The approval utilities are not exposed as
production API endpoints.

---

## 21. Logging and Monitoring

The service uses Python logging with rotating
local log files.

Monitoring information includes:

- Provider request outcomes.
- Provider latency.
- Token usage.
- Provider health.
- Embedding initialization.
- Embedding processing.
- Duplicate detection summaries.
- Pipeline processing times.
- Validation warnings.

Service monitoring endpoints:

    GET /api/v1/health
    GET /api/v1/ready

Readiness is based on configured credentials
and recorded provider availability.

It does not actively probe every external provider.

Production monitoring and centralized observability
remain future deployment requirements.

---

## 22. Failure Recovery Architecture

| Failure Scenario | Recovery Behavior |
|------------------|-------------------|
| Primary provider unavailable | Attempt eligible fallback |
| Invalid AI response | Reject and retry or fallback |
| Difficulty recommendation failure | Deterministic fallback |
| Embedding unavailable | Degraded duplicate screening |
| Quality assessment unavailable | Require recruiter review |
| Correction failure | Preserve original question |
| Final reassessment failure | Roll back correction |
| Final integrity failure | Return validation failure |
| Missing service credentials | Reject protected requests |

The service is designed to preserve original
interview content when correction fails.

Incomplete assessment must not be represented
as independently verified technical accuracy.

---

## 23. Deployment Architecture

Recommended initial deployment structure:

    Frontend Application
             |
             v
    HireIQ Backend Service
             |
       Private Network
             |
             v
    HireIQ AI Engine
             |
             +-- Local BGE-M3 Model
             |
             +-- External Gemini API
             |
             +-- External Groq API

The current development deployment uses:

- Python 3.12.
- FastAPI.
- Uvicorn.
- Local CPU embeddings.
- Environment-based configuration.

The current implementation processes interview
generation requests synchronously.

Production deployment should evaluate:

- Asynchronous job queues.
- Worker resource allocation.
- Model memory consumption.
- Concurrent request capacity.
- Distributed rate-limit coordination.
- Provider usage monitoring.
- Request cancellation behavior.

No production deployment capacity has been
validated during the current sprint.

---

## 24. Architecture Design Decisions

### API-First Architecture

Separates AI processing from frontend and
backend business logic.

### Multi-Provider Architecture

Reduces reliance on one external AI provider.

### Local Semantic Processing

Reduces dependence on external embedding APIs.

### Hybrid Validation

Combines structural rules, semantic signals
and AI-assisted technical assessment.

### Conditional Correction

Limits unnecessary provider requests and
preserves original content when correction fails.

### Request-Scoped Caching

Reduces repeated embedding computation without
introducing persistent candidate embedding storage.

### Human Approval

Maintains recruiter oversight because automated
quality assessment cannot guarantee correctness.

---

## 25. Known Architectural Limitations

- Quality scores are not independently calibrated.
- Semantic thresholds may produce false positives.
- LLM technical assessments can miss factual errors.
- Prompt safeguards are not absolute security guarantees.
- Provider state is process-local.
- Embedding caching has not undergone production
  concurrency testing.
- Large interview workloads remain unbenchmarked.
- Synchronous processing can create long requests.
- Final integrated correction requires additional
  representative live testing.
- Multilingual quality remains insufficiently evaluated.
- Production security and deployment remain unverified.

---

## 26. Future Architecture Enhancements

- Asynchronous interview generation.
- Distributed provider rate limiting.
- Dataset-based semantic threshold calibration.
- Independent technical correctness verification.
- Representative model accuracy benchmarking.
- Production monitoring dashboards.
- Expanded multilingual validation.
- Candidate response evaluation.
- Voice interview integration.
- Automated deployment pipelines.

These enhancements are outside the completed
Interview Intelligence sprint scope.

---

## 27. Architecture Conclusion

HireIQ AI Engine implements a modular interview
intelligence architecture combining cloud AI
providers, local semantic processing, deterministic
validation and conditional intelligent correction.

The implementation has completed local functional
testing, regression testing and an initial live
end-to-end API benchmark.

The architecture is ready for backend integration
review, subject to contract agreement, representative
quality evaluation, deployment testing and
production security validation.
