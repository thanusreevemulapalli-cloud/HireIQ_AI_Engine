
# HireIQ AI Engine
# Backend Integration and Technical Handover

Organization: Arah Infotech
Module: Interview Intelligence
Version: 1.0.0
Prepared By: AI/ML Development Team
Handover Date: 10 December 2026
Status: Ready for Backend Integration Review

---

## 1. Handover Overview

The Interview Intelligence module has completed
its planned local development, functional testing,
regression testing and initial live API verification.

The module is delivered as an independent FastAPI
service that communicates with the HireIQ backend
through structured REST APIs.

The AI Engine does not require direct access to
the HireIQ application database.

The current delivery focuses on interview question
generation, difficulty planning, reference answers,
duplicate detection, quality assessment and
conditional intelligent question correction.

---

## 2. Delivered Components

| Component | Status |
|-----------|--------|
| AI infrastructure | Implemented |
| Gemini integration | Implemented |
| Groq integration | Implemented |
| Task-based model routing | Implemented |
| API credential management | Implemented |
| Provider fallback | Implemented |
| Provider health monitoring | Implemented |
| Difficulty planning | Implemented |
| Interview question generation | Implemented |
| Mandatory domain questions | Implemented |
| Personalized questions | Implemented |
| Reference answer generation | Implemented |
| Semantic duplicate detection | Implemented |
| Individual question regeneration | Implemented |
| Deterministic quality validation | Implemented |
| Semantic relevance validation | Implemented |
| Technical quality assessment | Implemented |
| Hybrid quality scoring | Implemented |
| Intelligent question correction | Implemented |
| Correction rollback safeguards | Implemented |
| Request-scoped embedding caching | Implemented |
| FastAPI endpoints | Implemented |
| Internal service authentication | Implemented |
| Automated regression testing | Completed locally |
| API documentation | Prepared |
| Architecture documentation | Prepared |
| Testing documentation | Prepared |

Implementation status does not imply production
deployment or independently verified AI accuracy.

---

## 3. Handover Deliverables

### Application Source Code

    app/
    ├── config.py
    ├── main.py
    ├── core/
    ├── providers/
    ├── interview_intelligence/
    ├── document_intelligence/
    ├── prompts/
    ├── routes/
    ├── schemas/
    └── utils/

### Configuration Files

    requirements.txt
    .env.example
    .gitignore

### Documentation

    README.md
    docs/
    ├── API_INTEGRATION.md
    ├── ARCHITECTURE.md
    ├── TESTING_REPORT.md
    ├── BACKEND_HANDOVER.md
    └── openapi.json

### Testing Resources

    tests/
    └── fixtures/
        ├── approval_interview_baseline.json
        ├── hybrid_quality_baseline.json
        ├── interview_generation_baseline.json
        └── technical_quality_baseline.json

Root-level test scripts are also included.

The permanent fixtures contain synthetic
development interview data.

Document Intelligence is a separate workstream.
Its presence in the repository does not establish
completion of its implementation.

---

## 4. Responsibility Matrix

| Responsibility | Owner |
|----------------|-------|
| Resume parsing | Document Intelligence |
| Resume summarization | Document Intelligence |
| Job description summarization | Document Intelligence |
| Skill extraction | Document Intelligence |
| ATS compatibility scoring | Document Intelligence |
| Candidate-job relevance scoring | Document Intelligence |
| Difficulty planning | Interview Intelligence |
| Interview question generation | Interview Intelligence |
| Reference answer generation | Interview Intelligence |
| Duplicate detection | Interview Intelligence |
| Question quality validation | Interview Intelligence |
| Intelligent question correction | Interview Intelligence |
| Model routing and fallback | Shared AI infrastructure |
| User authentication | Backend |
| Recruiter authorization | Backend |
| Tenant management | Backend |
| Database persistence | Backend |
| Interview scheduling | Backend |
| Recruiter approval | Backend |
| Interview locking | Backend |
| Candidate invitation management | Backend |
| Candidate question delivery | Backend |
| User interface | Frontend |
| Production infrastructure | Deployment team |

The AI Engine provides intelligence services.

The backend remains responsible for authoritative
application state and business logic.

---

## 5. System Integration Flow

    Recruiter Creates Interview
                |
                v
    HireIQ Backend
                |
                v
    Document Intelligence
                |
                +-- Resume Summary
                +-- JD Summary
                +-- Candidate Skills
                +-- Required Skills
                +-- ATS Score
                +-- Relevance Score
                |
                v
    Backend Constructs Interview Configuration
                |
                v
    Interview Intelligence API
                |
                +-- Difficulty Planning
                +-- Question Generation
                +-- Reference Answers
                +-- Duplicate Detection
                +-- Quality Assessment
                +-- Conditional Correction
                |
                v
    Structured Interview Response
                |
                v
    Backend Stores Interview Draft
                |
                v
    Recruiter Reviews Questions
                |
                v
    Backend Approves Interview
                |
                v
    Backend Locks Interview
                |
                v
    Candidate Receives Authorized Questions

The Document Intelligence integration shown above
represents the intended combined system workflow.

The Interview Intelligence service currently
accepts prepared candidate context as input.

---

## 6. Local Installation

### Prerequisites

- Python 3.12.
- Git.
- Internet access for external AI providers.
- Authorized Gemini and Groq API credentials.
- Sufficient memory and storage for BGE-M3.
- Access to the project source repository.

### Step 1: Open the Project

Navigate to the HireIQ AI Engine root directory.

### Step 2: Create a Virtual Environment

Windows PowerShell:

    python -m venv venv

### Step 3: Activate the Environment

    .\venv\Scripts\Activate.ps1

Alternatively, use the virtual environment
Python executable directly.

### Step 4: Install Dependencies

    .\venv\Scripts\python.exe -m pip install -r requirements.txt

### Step 5: Verify Dependencies

    .\venv\Scripts\python.exe -m pip check

Expected result:

    No broken requirements found.

### Step 6: Create Environment Configuration

    Copy-Item .env.example .env

Populate the required credentials securely.

### Step 7: Start the AI Engine

    .\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

### Step 8: Verify Service Availability

    http://127.0.0.1:8000/api/v1/health

### Step 9: Open API Documentation

    http://127.0.0.1:8000/docs

Swagger documentation is enabled in the
development environment.

A fresh installation from the repository
remains to be independently verified.

---

## 7. Environment Configuration

The .env.example file defines the supported
environment configuration fields.

Required provider configuration includes:

    GEMINI_API_KEY_1=
    GEMINI_API_KEY_2=
    GEMINI_API_KEY_3=

    GROQ_API_KEY_1=
    GROQ_API_KEY_2=
    GROQ_API_KEY_3=

    AI_SERVICE_API_KEY=

Only authorized provider credentials should
be configured.

Multiple credentials are optional and must
comply with provider usage policies.

### Generate an Internal Service Key

    .\venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"

Store the generated key securely in both the
backend and AI Engine environments.

Do not commit actual environment credentials.

### Model Configuration

    GEMINI_MODEL=gemini-3.6-flash
    GROQ_MODEL=openai/gpt-oss-20b
    EMBEDDING_MODEL=BAAI/bge-m3
    EMBEDDING_DEVICE=cpu

Model identifiers and provider availability
must be verified during deployment.

Free-tier configuration flags express intended
usage policy but do not independently enforce
provider billing restrictions.

Provider-side quotas and billing controls
must be configured separately.

---

## 8. API Integration Contract

Base URL for local development:

    http://127.0.0.1:8000

Current API prefix:

    /api/v1

| Method | Endpoint |
|--------|----------|
| GET | / |
| GET | /api/v1/health |
| GET | /api/v1/ready |
| POST | /api/v1/interview/generate |
| POST | /api/v1/interview/difficulty |
| POST | /api/v1/interview/regenerate |
| POST | /api/v1/interview/duplicates |
| POST | /api/v1/interview/reference-answer |

Protected interview endpoints require:

    Content-Type: application/json
    X-API-Key: <AI_SERVICE_API_KEY>

The complete request and response structures
are documented in:

    docs/API_INTEGRATION.md

The machine-readable contract is available in:

    docs/openapi.json

The backend team should confirm the API prefix,
request schemas and response schemas before
finalizing integration.

---

## 9. Recommended Backend Integration Sequence

### Phase 1: Service Connectivity

- Configure the AI Engine base URL.
- Configure the internal service API key.
- Verify health and readiness endpoints.
- Confirm network connectivity.
- Verify unauthorized requests are rejected.

### Phase 2: Interview Generation

- Obtain prepared candidate context.
- Construct the interview configuration.
- Send the generation request.
- Validate the returned response.
- Store successful interview drafts.
- Handle structured generation failures.

### Phase 3: Recruiter Review

- Display generated questions.
- Display reference answers to authorized recruiters.
- Display difficulty distributions.
- Display quality warnings.
- Display duplicate warnings.
- Allow permitted question regeneration.
- Preserve mandatory recruiter questions.

### Phase 4: Interview Approval

- Validate recruiter permissions.
- Confirm the current interview version.
- Validate question counts and configuration.
- Require acknowledgement of unresolved warnings.
- Persist the approved interview snapshot.
- Record approval metadata.

### Phase 5: Candidate Delivery

- Validate candidate authorization.
- Lock the approved interview.
- Verify approved content integrity.
- Deliver candidate-safe question fields.
- Prevent unauthorized access to reference answers.

---

## 10. Backend Response Handling

The backend must inspect both HTTP status
and the response success field.

### Successful Generation

When success is true:

- Validate the question count.
- Store the returned question list.
- Store the interview configuration.
- Store quality and duplicate reports.
- Preserve the recruiter review requirement.

### Review Required

When status is review_required:

- Store the generated interview as a reviewable draft.
- Display relevant warnings to the recruiter.
- Do not automatically publish the interview.
- Require appropriate human review.

### Generation or Validation Failure

When success is false:

- Do not publish the generated interview.
- Preserve any existing valid interview version.
- Record appropriate failure information.
- Provide a controlled retry option.

HTTP 200 alone does not establish successful
interview generation.

---

## 11. Quality Assessment Integration

The backend should preserve:

- Overall quality score.
- Per-question quality scores.
- Technical assessment verdicts.
- Semantic relevance scores.
- Detected issues.
- Validation conflicts.
- Correction history.
- Review requirements.
- Validation completeness.

The frontend should present these values as
AI-assisted quality assessment signals.

Do not label the quality score as:

- Verified technical accuracy.
- Candidate competency score.
- Guaranteed question correctness.
- Interview success probability.

Quality thresholds are provisional.

Semantic similarity alone must not be used
to reject a valid interview question.

Recruiter review remains necessary.

---

## 12. Interview State Management

The backend owns the authoritative lifecycle.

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

Supported transitions:

| Current State | Allowed Next State |
|---------------|--------------------|
| draft | pending_approval |
| pending_approval | draft, approved |
| approved | pending_approval, locked |
| locked | None |

### Draft

Questions may be edited or regenerated according
to applicable configuration rules.

### Pending Approval

The recruiter reviews the interview and
acknowledges applicable warnings.

### Approved

The interview content is approved and protected
from modification.

An approved interview may be reopened through
an authorized backend operation.

### Locked

The interview is finalized for candidate delivery.

Question content and ordering must not change.

The backend must enforce these transitions
using persisted state and atomic operations.

---

## 13. Approval Utility Reference

The AI Engine includes:

    app/interview_intelligence/approval_manager.py

This module provides stateless utilities for:

- Approval readiness validation.
- Lifecycle transition validation.
- Question integrity hashing.
- Configuration integrity hashing.
- Interview reopening validation.
- Interview locking validation.
- Candidate-safe question projection.

These utilities are provided as implementation
references for the backend team.

They are not exposed as approval or locking
REST endpoints.

The backend must not assume that calling an
AI utility persists an interview state.

The backend may reuse equivalent validation
logic in its own technology stack.

---

## 14. Database Persistence Requirements

The backend should maintain appropriate records
for the following information.

### Interview Metadata

- Interview ID.
- Tenant ID.
- Candidate ID.
- Recruiter ID.
- Interview status.
- Interview version.
- Creation timestamp.
- Modification timestamp.

### Interview Configuration

- Candidate context.
- Domain configuration.
- Difficulty distribution.
- Mandatory questions.
- Personalized questions.
- Recruiter preferences.

### Generated Interview

- Ordered question list.
- Question identifiers.
- Question source.
- Question difficulty.
- Reference answers.
- Evaluation criteria.
- Expected keywords.
- Estimated question durations.

### Quality Information

- Quality assessment reports.
- Duplicate detection reports.
- Correction history.
- Warnings.
- Review requirements.

### Approval Information

- Approved question hash.
- Approved configuration hash.
- Approving recruiter.
- Approval timestamp.
- Lock timestamp.
- Warning acknowledgement.

The exact database schema is determined by
the backend team.

The AI Engine does not create or modify
application database records.

---

## 15. Candidate Data Protection

Candidate-facing responses should use an
explicit allowlist of authorized fields.

Example:

    {
      "question_number": 1,
      "total_questions": 10,
      "question": "Explain Python decorators.",
      "estimated_time_minutes": 4
    }

Never expose the complete internal AI response
to a candidate.

The backend must exclude:

- Reference answers.
- Expected keywords.
- Evaluation criteria.
- Internal quality reports.
- Technical assessment details.
- Correction history.
- Provider information.
- Internal service credentials.

Candidate access must be validated independently
of the internal AI service API key.

---

## 16. Timeout and Retry Handling

The current AI Engine uses synchronous
request processing.

The final two-question live benchmark completed
in approximately 18.37 seconds.

Larger interview requests may require
substantially more processing time.

An initial configurable backend timeout
of 180 seconds is recommended for integration
testing, not guaranteed production performance.

The backend should implement:

- Controlled request retries.
- Operation identifiers.
- Duplicate submission prevention.
- Interview version checks.
- Appropriate timeout handling.
- Failure recovery.

A backend timeout does not necessarily cancel
an AI operation already executing.

Repeated generation requests can consume
additional tokens and return different content.

Production workloads should evaluate asynchronous
job processing and durable operation tracking.

---

## 17. Security Requirements

Before production deployment:

- Use HTTPS.
- Restrict AI Engine network access.
- Store credentials in a secret manager.
- Enforce backend tenant isolation.
- Validate recruiter authorization.
- Validate candidate authorization.
- Prevent sensitive data logging.
- Review external provider data policies.
- Configure appropriate data retention.
- Establish request size and rate limits.
- Configure provider-side billing limits.
- Complete a source-code security audit.

The AI service API key must remain server-side.

The current authentication mechanism identifies
an authorized service, not an individual user.

Resume and job description data should be
minimized before transmission to external
AI providers.

---

## 18. Testing Evidence

The latest offline verification results:

| Test Category | Passed |
|---------------|--------|
| Question correction | 50/50 |
| FastAPI integration | 10/10 |
| Integrated pipeline | 22/22 |
| Hybrid quality validation | 20/20 |
| Approval utilities | 18/18 |
| Total | 120/120 |

No additional Gemini or Groq requests were
required for these final offline runs.

### Final Live Benchmark

| Metric | Result |
|--------|--------|
| Questions generated | 2 |
| End-to-end latency | 18.37 seconds |
| Reported pipeline tokens | 7874 |
| AI-assessed quality score | 94.12/100 |
| Embedding computations avoided | 44.44% |
| Pipeline success | True |
| Final status | review_required |

The live benchmark did not exercise automatic
correction because no correction was eligible.

Integrated correction safeguards were tested
using controlled regression scenarios.

Detailed testing evidence is documented in:

    docs/TESTING_REPORT.md

---

## 19. Repository Delivery Guidelines

The repository should include:

- Application source code.
- Test scripts.
- Synthetic regression fixtures.
- Dependency configuration.
- Environment configuration template.
- API specification.
- Technical documentation.

The repository must exclude:

- Actual .env files.
- API credentials.
- Virtual environments.
- Downloaded model weights.
- Runtime logs.
- Private candidate records.
- Generated benchmark outputs.
- Temporary update scripts.
- Backup files.
- Python cache files.

The backend team must configure its own
authorized environment credentials.

Model weights should be retrieved through
an approved deployment process.

---

## 20. Known Limitations

The current implementation has the following
known limitations:

- Synchronous interview generation.
- Process-local provider health state.
- Process-local credential cooldown state.
- Uncalibrated quality assessment thresholds.
- Potential semantic relevance false positives.
- Possible LLM technical assessment inaccuracies.
- Limited representative live correction testing.
- Limited multilingual evaluation.
- Unverified production concurrency.
- Unverified large interview workloads.
- Pending complete security audit.
- Pending clean-environment installation testing.
- Pending actual backend integration testing.

The implementation must not be represented as
fully production-ready until the relevant
deployment requirements are satisfied.

---

## 21. Features Outside Current Sprint Scope

The following features are outside the current
Interview Intelligence delivery:

- Voice-based interviews.
- Speech-to-text processing.
- Text-to-speech processing.
- Real-time candidate response evaluation.
- Candidate performance scoring.
- Interview scheduling.
- Candidate authentication.
- Recruiter authentication.
- Subscription management.
- Database persistence.
- Frontend implementation.
- Production infrastructure management.

Future development should be coordinated
with the project requirements and assigned
team responsibilities.

---

## 22. Backend Integration Acceptance Checklist

### Service Setup

- [ ] Source repository received.
- [ ] Clean virtual environment created.
- [ ] Dependencies installed successfully.
- [ ] Environment credentials configured.
- [ ] AI Engine starts successfully.
- [ ] Health endpoint verified.
- [ ] Readiness endpoint verified.

### API Integration

- [ ] API prefix agreed.
- [ ] OpenAPI specification reviewed.
- [ ] Internal authentication configured.
- [ ] Generation endpoint integrated.
- [ ] Difficulty endpoint integrated.
- [ ] Regeneration endpoint integrated.
- [ ] Duplicate endpoint integrated.
- [ ] Reference answer endpoint integrated.
- [ ] Structured failures handled.
- [ ] Timeout behavior verified.

### Application Integration

- [ ] Document Intelligence context connected.
- [ ] Interview configuration mapped.
- [ ] Interview persistence implemented.
- [ ] Recruiter review interface connected.
- [ ] Quality warnings displayed.
- [ ] Mandatory question protection enforced.
- [ ] Interview version checks implemented.
- [ ] Approval lifecycle enforced.
- [ ] Interview locking enforced.
- [ ] Candidate-safe response projection implemented.

### Security and Deployment

- [ ] Source-code secret audit completed.
- [ ] Tenant isolation verified.
- [ ] User authorization verified.
- [ ] Candidate data protection verified.
- [ ] Representative workload testing completed.
- [ ] Concurrent request testing completed.
- [ ] Provider billing controls configured.
- [ ] Production monitoring configured.
- [ ] Production deployment validated.

---

## 23. Handover Status

| Area | Current Status |
|------|----------------|
| Interview Intelligence implementation | Completed locally |
| AI infrastructure | Implemented |
| API endpoints | Implemented |
| Local regression verification | Completed |
| Initial live API verification | Completed |
| Technical documentation | Prepared |
| Repository security verification | Pending final review |
| Backend integration | Pending |
| Production deployment | Pending |

The current delivery is ready for backend
integration review.

Final acceptance requires agreement between
the AI/ML, backend and project teams.

---

## 24. Handover Acknowledgement

Delivered by:

    AI/ML Development Team

Received by:

    Backend Development Team

Review status:

    Pending backend integration review

Acceptance date:

    To be confirmed

Outstanding integration issues:

    To be recorded during backend review

---

## 25. Conclusion

The HireIQ Interview Intelligence module
provides a modular AI service for context-aware
interview generation and quality assessment.

The service combines multi-provider AI routing,
local semantic processing, deterministic
validation and conditional intelligent correction.

The current implementation has successfully
completed its planned local development and
regression verification.

The next project milestone is backend integration,
followed by representative workload evaluation,
security validation and production deployment.
