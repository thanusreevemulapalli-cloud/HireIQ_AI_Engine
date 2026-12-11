
# HireIQ AI Engine

## 1. Project Overview

HireIQ AI Engine is a modular AI/ML microservice designed
to support intelligent recruitment and automated interview
question generation within the HireIQ platform.

The engine combines cloud-based large language models,
local semantic embedding models, deterministic validation,
and intelligent correction mechanisms to generate
structured, context-aware interview questions.

The service follows an API-first architecture, allowing
the HireIQ backend to communicate with AI/ML components
independently of the frontend and database infrastructure.

## 2. Project Information

- Organization: Arah Infotech
- Product: HireIQ
- Module: Interview Intelligence
- Version: 1.0.0
- Architecture: API-first AI/ML microservice
- Programming Language: Python 3.12
- API Framework: FastAPI
- Development Status: Functional testing completed;
  backend integration pending.

## 3. Core Features

### AI-Powered Interview Generation

- Resume and job description context-based questions.
- Domain-specific interview configuration.
- Easy, medium, and hard difficulty levels.
- Manual, automatic, and hybrid difficulty planning.
- AI-generated and recruiter-provided questions.
- Mandatory domain-specific questions.
- Personalized interview questions.
- Configurable interview duration estimates.
- Reference answers and evaluation criteria.

### Multi-Provider AI Infrastructure

- Gemini and Groq model integration.
- Task-based intelligent model routing.
- Round-robin API key selection.
- Provider fallback mechanisms.
- Bounded retry handling.
- Reactive rate-limit and cooldown management.
- Provider health monitoring.
- Structured JSON response validation.

### Semantic Intelligence

- Local BAAI/bge-m3 embedding model.
- Semantic similarity analysis.
- Exact duplicate detection.
- Potential duplicate identification.
- Question overlap detection.
- Resume and job description relevance screening.
- Request-scoped embedding caching.

### Hybrid Quality Intelligence

The engine uses three complementary validation layers:

1. Deterministic validation using Python.
2. Semantic validation using BGE-M3 embeddings.
3. Technical assessment using large language models.

The quality assessment considers:

| Quality Dimension | Weight |
|-------------------|--------|
| Technical accuracy | 25% |
| Job relevance | 20% |
| Difficulty alignment | 15% |
| Clarity | 15% |
| Domain alignment | 10% |
| Time feasibility | 10% |
| Fairness | 5% |

Quality scores and semantic thresholds are provisional
and require calibration against representative datasets.

### Intelligent Question Correction

- Identification of eligible low-quality AI questions.
- Targeted reference answer correction.
- Question and reference answer correction.
- Preservation of immutable question metadata.
- Protection of recruiter-provided questions.
- Semantic duplicate revalidation.
- Confidence-based correction acceptance.
- Primary-provider validation requirements.
- Final quality reassessment.
- Automatic rollback when acceptance checks fail.

The integrated pipeline currently permits a maximum
of one quality correction per interview request.

### Security and Reliability

- Internal service API key authentication.
- Strict Pydantic request validation.
- Environment-based credential management.
- Sanitized provider error handling.
- Request-scoped embedding cache cleanup.
- Protected recruiter-provided questions.
- Mandatory recruiter approval before candidate delivery.

## 4. Technology Stack

| Component | Technology |
|-----------|------------|
| Programming language | Python 3.12 |
| API framework | FastAPI |
| ASGI server | Uvicorn |
| Primary technical assessment | Gemini |
| Fast question generation | Groq |
| Embedding model | BAAI/bge-m3 |
| Embedding framework | Sentence Transformers |
| ML framework | PyTorch |
| Numerical operations | NumPy |
| Validation | Pydantic |
| Configuration | Pydantic Settings |
| Testing | Pytest |
| API communication | HTTP/JSON |
| Logging | Python Logging |
| Environment management | Python virtual environment |

## 5. AI Model Configuration

| Model | Primary Responsibility |
|-------|------------------------|
| Gemini | Hard questions, custom questions, reference answers, technical assessment and correction |
| Groq | Easy and medium question generation |
| BGE-M3 | Semantic similarity, relevance screening and duplicate detection |

Configured model identifiers:

- Gemini: gemini-3.6-flash
- Groq: openai/gpt-oss-20b
- Embeddings: BAAI/bge-m3

Provider model identifiers are configurable through
environment variables and depend on provider availability.

Groq can serve as a fallback for technical assessment.
Fallback-only or mixed-provider technical assessments
cannot authorize automatic correction acceptance.

## 6. System Architecture

    HireIQ Backend
          |
          v
    FastAPI Service
          |
          v
    Authentication and Request Validation
          |
          v
    Interview Intelligence Pipeline
          |
          +-- Difficulty Planning
          |
          +-- AI Question Generation
          |       |
          |       +-- Model Router
          |       +-- API Key Manager
          |       +-- Gemini / Groq
          |       +-- Provider Fallback
          |
          +-- Semantic Duplicate Detection
          |
          +-- Reference Answer Enrichment
          |
          +-- Hybrid Quality Validation
          |       |
          |       +-- Deterministic Validation
          |       +-- Semantic Validation
          |       +-- Technical Assessment
          |
          +-- Conditional Question Correction
          |
          +-- Final Quality Reassessment
          |
          +-- Final Integrity Validation
          |
          v
    Structured API Response
          |
          v
    Backend Persistence and Recruiter Approval

## 7. Project Structure

    HireIQ_AI_Engine/
    |
    |-- app/
    |   |-- config.py
    |   |-- main.py
    |   |
    |   |-- core/
    |   |   |-- key_manager.py
    |   |   |-- round_robin.py
    |   |   |-- rate_limiter.py
    |   |   |-- fallback_manager.py
    |   |   |-- model_router.py
    |   |   |-- health_monitor.py
    |   |   |-- validator.py
    |   |   |-- embedding_service.py
    |   |   |-- service_auth.py
    |   |
    |   |-- providers/
    |   |   |-- base.py
    |   |   |-- gemini.py
    |   |   |-- groq.py
    |   |
    |   |-- interview_intelligence/
    |   |   |-- difficulty_manager.py
    |   |   |-- question_generator.py
    |   |   |-- custom_questions.py
    |   |   |-- duplicate_detector.py
    |   |   |-- reference_answers.py
    |   |   |-- question_regenerator.py
    |   |   |-- quality_validator.py
    |   |   |-- semantic_validator.py
    |   |   |-- technical_validator.py
    |   |   |-- hybrid_quality_validator.py
    |   |   |-- question_corrector.py
    |   |   |-- interview_pipeline.py
    |   |   |-- approval_manager.py
    |   |
    |   |-- document_intelligence/
    |   |
    |   |-- prompts/
    |   |   |-- interview/
    |   |       |-- question_generation.py
    |   |
    |   |-- routes/
    |   |   |-- interview.py
    |   |   |-- document.py
    |   |
    |   |-- schemas/
    |   |   |-- interview.py
    |   |   |-- api.py
    |   |
    |   |-- utils/
    |       |-- logger.py
    |
    |-- tests/
    |-- models/
    |-- logs/
    |-- .env
    |-- .env.example
    |-- .gitignore
    |-- requirements.txt
    |-- README.md

This structure highlights the main service components.
Development scripts, test scripts and generated reports
are omitted from the tree for readability.

Document Intelligence is a separate workstream and
is not included in this module's completion claim.

## 8. Installation and Setup

### Prerequisites

- Python 3.12
- Git
- Internet connectivity for cloud AI providers
- Authorized Gemini and Groq API credentials
- Sufficient RAM and disk space for BGE-M3

Recommended development configuration:

- 16 GB RAM
- At least 10 GB available disk space
- Multi-core CPU
- GPU optional

These are development recommendations, not validated
production capacity requirements.

### Clone the Repository

    git clone <repository-url>
    cd HireIQ_AI_Engine

Replace the repository URL with the authorized company
repository address.

### Create a Virtual Environment

Windows:

    python -m venv venv
    .\venv\Scripts\Activate.ps1

Linux or macOS:

    python3 -m venv venv
    source venv/bin/activate

Use the existing virtual environment if one is already
configured.

### Install Dependencies

Windows:

    .\venv\Scripts\python.exe -m pip install -r requirements.txt

Linux or macOS:

    python -m pip install -r requirements.txt

### Configure Environment Variables

Windows PowerShell:

    Copy-Item .env.example .env

Linux or macOS:

    cp .env.example .env

Only copy the example file when creating a new
configuration. Do not overwrite an existing .env file.

Configure the following credentials:

    GEMINI_API_KEY_1=
    GEMINI_API_KEY_2=
    GEMINI_API_KEY_3=

    GROQ_API_KEY_1=
    GROQ_API_KEY_2=
    GROQ_API_KEY_3=

    AI_SERVICE_API_KEY=

Additional provider keys are optional.

Only use credentials authorized by the organization.
Multiple keys must not be used to bypass provider quotas.

Generate an internal service authentication key:

    python -c "import secrets; print(secrets.token_urlsafe(48))"

Store the generated value securely in AI_SERVICE_API_KEY.

Never commit the .env file or expose credentials in
frontend applications, logs or public repositories.

## 9. Running the Application

Windows PowerShell:

    .\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

Linux or macOS:

    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

Local service URL:

    http://127.0.0.1:8000

Swagger API documentation:

    http://127.0.0.1:8000/docs

ReDoc documentation:

    http://127.0.0.1:8000/redoc

OpenAPI schema:

    http://127.0.0.1:8000/openapi.json

Interactive documentation is enabled in the development
environment.

The embedding model is loaded lazily during the first
operation that requires embeddings. Initial requests
may therefore experience additional latency.

## 10. Available API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/v1/interview/generate | Generate a complete interview |
| POST | /api/v1/interview/difficulty | Generate a difficulty plan |
| POST | /api/v1/interview/regenerate | Regenerate an eligible question |
| POST | /api/v1/interview/duplicates | Detect duplicate questions |
| POST | /api/v1/interview/reference-answer | Generate a reference answer |
| GET | /api/v1/health | Check service liveness |
| GET | /api/v1/ready | Check service readiness |

The API prefix is subject to agreement with the
HireIQ backend integration team.

### Authentication

Protected interview endpoints require:

    Content-Type: application/json
    X-API-Key: <AI_SERVICE_API_KEY>

The service key must remain on the backend.

Health and readiness endpoints do not require the
interview service authentication key.

### Response Handling

The backend must inspect both the HTTP status code
and the structured response body.

A successful HTTP response does not necessarily mean
that interview generation or quality validation succeeded.

Possible interview generation statuses include:

- completed
- review_required
- generation_failed
- validation_failed

Generated interviews require recruiter approval.

Readiness checks reflect configured credentials and
recorded provider health. They do not independently
verify live provider availability on every request.

## 11. Responsibility Boundaries

### AI/ML Service Responsibilities

- Interview difficulty planning.
- Context-aware question generation.
- Reference answer generation.
- Semantic duplicate detection.
- Quality assessment.
- Intelligent question correction.
- Structured AI response delivery.
- Model routing and provider fallback.

### HireIQ Backend Responsibilities

- User authentication and authorization.
- Tenant and company management.
- Database persistence.
- Candidate and recruiter management.
- Interview scheduling.
- Recruiter approval workflows.
- Interview locking and version control.
- Candidate invitation and access control.
- Candidate-facing question delivery.
- Audit logging and business workflows.

The AI service does not independently persist interview
records or enforce backend approval workflows.

Approval-related utilities are available for integration
reference, but the backend remains responsible for
authoritative approval and locking state.

Reference answers and evaluation criteria must not
be exposed to candidates.

## 12. Testing

Run the combined regression suite:

    .\venv\Scripts\python.exe -m pytest test_question_corrector.py test_ai_api.py test_integrated_pipeline.py -q

Run the hybrid quality validation test:

    .\venv\Scripts\python.exe test_hybrid_quality_validator.py

Run the live end-to-end benchmark:

    .\venv\Scripts\python.exe test_final_live_pipeline.py

The live benchmark consumes real provider API tokens.
Regression tests use mocked responses where applicable.

Use synthetic candidate data for testing.

## 13. Testing Results

Testing completed on 10 December 2026.

| Test Category | Passed Checks |
|---------------|---------------|
| Hybrid quality validation | 20/20 |
| Intelligent question correction | 50/50 |
| FastAPI integration | 10/10 |
| Integrated pipeline | 22/22 |
| Confidence and provider safety | 6/6 |
| Saved live response verification | 11/11 |
| Total recorded checks | 119/119 |

The combined regression suite passed 82 tests in
12.27 seconds.

The 119 checks represent results accumulated across
multiple test executions, not a single independent
test suite or an accuracy measurement.

## 14. Live Performance Benchmark

Benchmark environment:

- Local Windows development environment
- CPU-based BGE-M3 embeddings
- Gemini and Groq cloud providers
- Two generated interview questions
- Cold embedding model initialization

| Metric | Observed Result |
|--------|-----------------|
| HTTP status | 200 |
| Pipeline success | True |
| End-to-end latency | 18.37 seconds |
| Question generation | 3.20 seconds |
| Initial duplicate detection | 7.49 seconds |
| Hybrid quality validation | 7.63 seconds |
| Embedding model loading | 4.54 seconds |
| Generated questions | 2 |
| AI-assessed quality score | 94.12/100 |
| Reported generation tokens | 4,251 |
| Reported quality validation tokens | 3,623 |
| Reported pipeline tokens | 7,874 |
| Embedding requests | 9 |
| Actual embedding computations | 5 |
| Embedding cache hits | 4 |
| Embedding computation savings | 44.44% |
| Automatic corrections applied | 0 |
| Final status | review_required |
| Approval status | pending_approval |

The benchmark successfully exercised question generation,
semantic analysis, technical assessment and structured
API response delivery.

Automatic correction was not required during this run.
Correction and rollback paths were separately tested.

The original benchmark script encountered a display-only
enum serialization error after saving the API response.
The script was corrected, and the saved response passed
11 additional verification checks without new API calls.

Reported pipeline tokens do not necessarily include
every auxiliary provider operation.

These measurements are specific to one small live
workload and are not production performance guarantees.

## 15. Security Guidelines

- Never commit provider API credentials.
- Never commit the internal service API key.
- Restrict the AI service to authorized backend clients.
- Use HTTPS in deployed environments.
- Apply appropriate network access restrictions.
- Avoid storing real candidate data in test fixtures.
- Prevent candidate access to reference answers.
- Validate and sanitize all incoming requests.
- Review provider data processing and retention policies.
- Use authorized provider quotas and billing controls.
- Do not treat environment flags as billing guarantees.

## 16. Known Limitations

- AI-generated technical answers may contain errors.
- Quality scores are not independently calibrated.
- Semantic relevance thresholds can produce false positives.
- Recruiter review remains mandatory.
- Production concurrency has not been benchmarked.
- Large interview workloads require additional testing.
- Provider availability and latency may vary.
- The current API uses synchronous request processing.
- Provider cooldowns and caches are process-local.
- The final integrated correction path requires additional
  representative live testing.
- Multilingual interview quality requires further evaluation.
- Backend integration and deployment validation are pending.
- Candidate response evaluation and voice interview features
  are outside the current sprint scope.

## 17. Future Enhancements

- Dataset-based quality score calibration.
- Representative interview accuracy evaluation.
- Asynchronous interview generation jobs.
- Production load and concurrency testing.
- Expanded multilingual support.
- Distributed rate-limit management.
- Production observability and monitoring.
- Independent technical answer verification.
- Candidate response evaluation integration.

## 18. Development Status

The Interview Intelligence module has completed local
functional development, regression testing and an
initial live API integration benchmark.

The module is ready for backend integration review,
subject to API contract agreement, deployment testing,
security review and representative quality evaluation.

## 19. Maintainer

Developed as part of the HireIQ AI/ML internship
workstream at Arah Infotech.

Module: Interview Intelligence

Copyright and distribution are subject to the
organization's repository and intellectual property
policies.
