
# HireIQ AI Engine
# API Integration Guide

Version: 1.0.0
Module: Interview Intelligence
Organization: Arah Infotech
Last Updated: 10 December 2026

---

## 1. Purpose

This document describes the integration between the
HireIQ backend and the HireIQ AI Engine.

The AI Engine exposes REST APIs for interview question
generation, difficulty planning, question regeneration,
duplicate detection and reference answer generation.

The backend communicates with the AI Engine using
HTTP requests and structured JSON responses.

The AI Engine operates independently of the frontend
and application database.

---

## 2. Integration Architecture

    HireIQ Frontend
           |
           v
    HireIQ Backend
           |
           | HTTP / JSON
           | Internal Service API Key
           |
           v
    HireIQ AI Engine
           |
           +-- Gemini
           +-- Groq
           +-- Local BGE-M3 Embeddings
           |
           v
    Structured AI Response
           |
           v
    HireIQ Backend
           |
           +-- Database Persistence
           +-- Recruiter Review
           +-- Interview Approval
           +-- Candidate Delivery

The frontend must not directly access the AI Engine
using the internal service authentication key.

---

## 3. Base URL

Local development:

    http://127.0.0.1:8000

API prefix:

    /api/v1

Interactive API documentation:

    http://127.0.0.1:8000/docs

OpenAPI specification:

    http://127.0.0.1:8000/openapi.json

Production URLs will be determined during deployment.

The current API prefix must be confirmed with the
backend integration team.

---

## 4. Authentication

All Interview Intelligence POST endpoints require
an internal service API key.

Required HTTP headers:

    Content-Type: application/json
    X-API-Key: <AI_SERVICE_API_KEY>

The authentication key must match the value configured
in the AI Engine environment.

The backend must store this key securely.

Do not expose it in:

- Frontend source code.
- Browser storage.
- Public repositories.
- Candidate-facing requests.
- Application logs.

Missing or invalid service credentials return HTTP 401.

If service authentication has not been configured,
protected endpoints return HTTP 503.

Health and readiness endpoints are not protected by
the interview service API key.

---

## 5. API Endpoint Summary

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | /api/v1/health | Service liveness |
| GET | /api/v1/ready | Service readiness |
| POST | /api/v1/interview/generate | Complete interview generation |
| POST | /api/v1/interview/difficulty | Difficulty planning |
| POST | /api/v1/interview/regenerate | Individual question regeneration |
| POST | /api/v1/interview/duplicates | Duplicate detection |
| POST | /api/v1/interview/reference-answer | Reference answer generation |

---

## 6. Health Check

### Endpoint

    GET /api/v1/health

### Purpose

Determines whether the AI Engine process is running.

### Illustrative Response

    {
      "success": true,
      "status": "running",
      "application": "HireIQ_AI_Engine",
      "version": "1.0.0",
      "timestamp": "2026-12-10T09:00:00+00:00"
    }

HTTP 200 indicates that the service is running.

A successful health check does not guarantee that
external AI providers are available.

---

## 7. Readiness Check

### Endpoint

    GET /api/v1/ready

### Purpose

Determines whether the service is configured and
currently considers an AI provider available.

### Illustrative Response

    {
      "success": true,
      "status": "ready",
      "authentication_configured": true,
      "provider_available": true,
      "provider_health": "operational",
      "embedding_status": "ready",
      "timestamp": "2026-12-10T09:00:00+00:00"
    }

### HTTP Status Codes

- 200: Service ready.
- 503: Service not ready.

Readiness is based on configuration and recorded
provider health.

It is not a live external provider availability test.

The embedding model may remain unloaded until the
first request that requires semantic processing.

---

## 8. Generate Complete Interview

### Endpoint

    POST /api/v1/interview/generate

### Purpose

Generates a complete interview using candidate context,
job requirements and recruiter configuration.

The pipeline performs:

1. Difficulty planning.
2. AI question generation.
3. Mandatory question inclusion.
4. Personalized question inclusion.
5. Duplicate detection.
6. Reference answer enrichment.
7. Hybrid quality validation.
8. Conditional question correction.
9. Final integrity validation.

### Request Body

    {
      "request": {
        "candidate_context": {
          "resume_summary": "Junior AI/ML engineer with Python, SQL and machine learning experience.",
          "jd_summary": "Seeking a junior AI/ML engineer with strong Python and machine learning fundamentals.",
          "job_title": "Junior AI/ML Engineer",
          "candidate_skills": [
            "Python",
            "SQL",
            "Machine Learning"
          ],
          "required_skills": [
            "Python",
            "Machine Learning"
          ],
          "matched_skills": [
            "Python",
            "Machine Learning"
          ],
          "missing_skills": [],
          "experience_years": 1.0,
          "ats_score": 85.0,
          "relevance_score": 90.0
        },
        "configuration": {
          "total_questions": 3,
          "generation_mode": "hybrid",
          "domains": [
            {
              "domain_name": "Python",
              "total_questions": 2,
              "difficulty_mode": "manual",
              "difficulty_distribution": {
                "easy": 1,
                "medium": 1,
                "hard": 0
              },
              "focus_skills": [
                "Python",
                "Functions",
                "Data Structures"
              ],
              "mandatory_questions": [
                {
                  "question": "Explain Python decorators with an example.",
                  "difficulty": "medium",
                  "category": "technical",
                  "target_skills": [
                    "Python"
                  ]
                }
              ]
            }
          ],
          "personalised_questions": [
            {
              "question": "Describe a challenging machine learning project you completed.",
              "difficulty": "medium",
              "category": "personalised",
              "required": true,
              "include_in_interview": true
            }
          ],
          "preferences": {
            "focus_skills": [
              "Python",
              "Machine Learning"
            ],
            "preferred_categories": [
              "technical",
              "coding"
            ],
            "excluded_topics": [
              "Blockchain"
            ],
            "language": "en",
            "include_reference_answers": true,
            "include_follow_up_questions": false
          }
        }
      },
      "auto_regenerate_duplicates": true,
      "enrich_reference_answers": true
    }

### Expected Question Distribution

- Total questions: 3
- Domain questions: 2
- Mandatory domain questions: 1
- Personalized questions: 1
- AI-generated questions: 1
- Recruiter-provided questions: 2
- Easy questions: 1
- Medium questions: 2
- Hard questions: 0

### Candidate Context Fields

| Field | Type | Description |
|-------|------|-------------|
| resume_summary | string | Candidate resume summary |
| jd_summary | string | Job description summary |
| job_title | string or null | Target job role |
| candidate_skills | array | Candidate skills |
| required_skills | array | Required job skills |
| matched_skills | array | Matching skills |
| missing_skills | array | Missing skills |
| experience_years | number or null | Relevant experience |
| ats_score | number or null | ATS compatibility score |
| relevance_score | number or null | Candidate-job relevance |

Resume and job description summaries are required.

ATS and relevance scores are optional and must be
between 0 and 100 when supplied.

ATS scores are not used as the sole basis for
determining interview difficulty.

---

## 9. Interview Configuration Rules

### Generation Modes

| Mode | Description |
|------|-------------|
| ai | AI-generated questions |
| manual | Recruiter-provided questions |
| hybrid | Combination of AI and recruiter questions |

### Difficulty Modes

| Mode | Description |
|------|-------------|
| manual | Recruiter specifies exact distribution |
| automatic | AI recommends difficulty distribution |
| hybrid | Recruiter specifies minimum counts and AI allocates remaining questions |

### Difficulty Levels

- easy
- medium
- hard

### Supported Question Categories

- technical
- coding
- problem_solving
- behavioral
- situational
- project_based
- role_specific
- personalised

### Question Sources

- ai
- manual
- recruiter_domain
- recruiter_personalised

### Validation Rules

- Total questions must be between 1 and 50.
- Domain names must be unique.
- Domain totals and included personalized questions
  must equal the configured interview total.
- Mandatory questions must fit within domain totals.
- Manual difficulty counts must equal the domain total.
- Automatic difficulty mode must not include a manual
  difficulty distribution.
- Hybrid difficulty counts act as minimum allocations.
- Required personalized questions must be included.
- Recruiter-provided questions are protected from
  automatic replacement.

---

## 10. Interview Generation Response

The following is an abbreviated illustrative response.
The actual response includes full question objects
and detailed validation reports.

    {
      "success": true,
      "status": "review_required",
      "approval_status": "pending_approval",
      "total_questions": 3,
      "expected_questions": 3,
      "ai_question_count": 1,
      "manual_question_count": 2,
      "difficulty_distribution": {
        "easy": 1,
        "medium": 2,
        "hard": 0
      },
      "estimated_duration_minutes": 10,
      "language": "en",
      "generation_mode": "hybrid",
      "questions": [],
      "quality_review_required": true,
      "semantic_review_required": false,
      "reference_review_required": false,
      "recruiter_approval_required": true,
      "providers_used": [
        "gemini",
        "groq"
      ],
      "warnings": [],
      "errors": []
    }

The empty questions array above is an abbreviation
for documentation purposes only.

A successful real response must contain the configured
number of questions.

### Question Object Example

    {
      "question": "Explain Python decorators with an example.",
      "domain": "Python",
      "difficulty": "medium",
      "category": "technical",
      "source": "recruiter_domain",
      "mandatory": true,
      "target_skills": [
        "Python"
      ],
      "reference_answer": "A decorator wraps a function or class to extend or modify its behavior.",
      "expected_keywords": [
        "wrapper",
        "function",
        "decorator"
      ],
      "evaluation_criteria": [
        "Explains the purpose of decorators.",
        "Provides an appropriate Python example."
      ],
      "follow_up_questions": [],
      "estimated_time_minutes": 4
    }

Reference answers and evaluation criteria are internal
recruiter-facing information.

---

## 11. Generation Status Handling

| Status | Backend Action |
|--------|----------------|
| completed | Store interview for recruiter approval |
| review_required | Display warnings and request recruiter review |
| generation_failed | Do not publish interview |
| validation_failed | Do not publish interview |

The backend must inspect the success field in addition
to the HTTP status code.

HTTP 200 can contain a structured generation failure.

The completed status does not mean that the interview
has been approved or can be delivered to candidates.

---

## 12. Quality Validation Response

The generation response may include:

    quality_review_required
    quality_validation
    quality_correction
    quality_validation_tokens
    quality_correction_tokens
    reported_pipeline_tokens

### Quality Validation Structure

    {
      "enabled": true,
      "initial_report": {},
      "final_report": {},
      "technical_accuracy_verified": false
    }

Initial and final reports contain detailed assessment
results when available.

Report fields may include:

- Overall quality score.
- Per-question quality scores.
- Semantic relevance scores.
- Technical assessment verdicts.
- Detected issues.
- Conflicting validation signals.
- Correction eligibility.
- Validation completeness.
- Provider information.
- Processing time.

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

Quality scores are provisional AI-assisted assessments.

They must not be presented as verified accuracy
percentages or used as automatic candidate scores.

### Quality Correction Structure

    {
      "enabled": true,
      "maximum_corrections": 1,
      "report": null
    }

A null correction report may indicate that automatic
correction was not required or was not attempted.

Automatic correction is restricted to eligible
AI-generated questions.

The integrated pipeline permits a maximum of one
quality correction per interview generation request.

Corrections are subject to final quality reassessment
and rollback safeguards.

---

## 13. Difficulty Recommendation API

### Endpoint

    POST /api/v1/interview/difficulty

### Purpose

Calculates the difficulty distribution and generation
plan before interview generation.

### Request Format

    {
      "request": {
        "candidate_context": {},
        "configuration": {}
      }
    }

Replace both empty objects with the complete candidate
context and interview configuration from Section 8.

### Response Fields

- generation_mode
- total_questions
- manual_question_count
- ai_question_count
- difficulty_distribution
- estimated_duration_minutes
- domain_plans
- generation_tasks

### Default Estimated Question Duration

| Difficulty | Estimated Duration |
|------------|--------------------|
| Easy | 2 minutes |
| Medium | 4 minutes |
| Hard | 6 minutes |

These durations are planning estimates and may require
recruiter adjustment for complex questions.

Automatic and hybrid difficulty planning may invoke
external AI providers.

---

## 14. Question Regeneration API

### Endpoint

    POST /api/v1/interview/regenerate

### Purpose

Replaces an eligible AI-generated question while
preserving interview configuration constraints.

### Request Format

    {
      "request": {
        "candidate_context": {},
        "configuration": {}
      },
      "questions": [],
      "question_index": 0,
      "custom_instructions": "Use a practical Python scenario.",
      "approval_status": "draft"
    }

The backend must supply:

- Complete original candidate context.
- Complete interview configuration.
- Complete current question list.
- Zero-based index of the question to replace.
- Current authoritative interview approval status.

The empty objects and array are placeholders and
must be populated before sending the request.

### Regeneration Rules

- Only draft or pending approval interviews are eligible.
- Only non-mandatory AI-generated questions are eligible.
- Recruiter-provided questions cannot be regenerated.
- Original domain and difficulty must be preserved.
- Original category must be preserved.
- Total interview question count must remain unchanged.
- Duplicate and semantic overlap checks are performed.

### Response Fields

- success
- question_index
- original_question
- replacement_question
- questions
- total_questions
- approval_status
- semantic_review_required
- providers_used
- total_tokens
- attempts
- processing_time_ms
- warnings

If regeneration fails, the original question list
is preserved.

The backend must not overwrite the stored interview
unless regeneration succeeds and the interview version
is still current.

This endpoint performs regeneration-specific checks.
It does not automatically rerun the complete integrated
hybrid quality correction pipeline.

---

## 15. Duplicate Detection API

### Endpoint

    POST /api/v1/interview/duplicates

### Purpose

Identifies exact duplicates and semantically overlapping
questions.

### Request Example

    {
      "questions": [
        {
          "question": "What is a Python list?",
          "domain": "Python",
          "difficulty": "easy",
          "category": "technical",
          "source": "ai"
        },
        {
          "question": "What is a Python list?",
          "domain": "Python",
          "difficulty": "easy",
          "category": "technical",
          "source": "ai"
        }
      ],
      "include_related": false
    }

### Response Fields

- success
- status
- total_questions
- total_comparisons
- semantic_analysis_available
- exact_duplicate_count
- potential_duplicate_count
- high_overlap_count
- related_count
- regeneration_required
- regeneration_indices
- review_required
- matches
- thresholds
- processing_time_ms
- warnings

### Semantic Thresholds

| Classification | Similarity Threshold |
|----------------|----------------------|
| Potential duplicate | 0.95 |
| High overlap | 0.85 |
| Related | 0.75 |

Exact duplicates are also detected using deterministic
text normalization.

Semantic thresholds are provisional and require
representative dataset calibration.

Semantic similarity alone must not be interpreted as
proof that two questions are interchangeable.

If semantic processing is unavailable, the service
can return degraded deterministic duplicate results.

---

## 16. Reference Answer API

### Endpoint

    POST /api/v1/interview/reference-answer

### Purpose

Generates a reference answer and evaluation criteria
for an individual interview question.

### Request Example

    {
      "question": "Explain the difference between Python lists and tuples.",
      "difficulty": "easy",
      "domain": "Python",
      "category": "technical",
      "target_skills": [
        "Python",
        "Data Structures"
      ],
      "language": "en"
    }

### Illustrative Response

    {
      "reference_answer": "Lists are mutable sequences, while tuples are immutable sequences. Both preserve element order.",
      "expected_keywords": [
        "mutable",
        "immutable",
        "sequence"
      ],
      "evaluation_criteria": [
        "Correctly distinguishes mutability.",
        "Provides an appropriate example."
      ],
      "alternative_answers": []
    }

Reference answers are AI-generated and require
appropriate recruiter review.

---

## 17. Error Handling

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | Request processed; inspect response body |
| 401 | Missing or invalid service API key |
| 422 | Invalid request payload |
| 500 | Internal service error |
| 503 | Service unavailable or not configured |

### Request Validation Error Example

    {
      "success": false,
      "error_code": "VALIDATION_ERROR",
      "message": "Invalid request payload",
      "details": [
        "body.request: missing"
      ]
    }

Some HTTP errors use the standard FastAPI detail field:

    {
      "detail": "Error description"
    }

The backend must support both error response formats.

Do not assume that every provider error is returned
as its original HTTP status code.

Provider failures may be handled internally through
fallback or structured generation failure responses.

---

## 18. Timeout and Retry Recommendations

The current AI Engine processes requests synchronously.

Interview generation latency depends on:

- Number of questions.
- Difficulty configuration.
- AI provider response time.
- Provider retries and fallback.
- Embedding model initialization.
- Quality validation.
- Automatic correction.
- Reference answer enrichment.

A small two-question live benchmark completed in
18.37 seconds.

This is not a guaranteed response time for larger
interviews.

For initial backend integration, use a configurable
request timeout, such as 180 seconds, and adjust it
after representative workload testing.

Do not automatically retry generation requests without
checking the current backend operation state.

Repeated requests can generate different questions
and consume additional provider tokens.

The backend should implement:

- Operation identifiers.
- Duplicate submission prevention.
- Controlled retry policies.
- Interview version checks.
- Request cancellation handling.
- Appropriate failure reporting.

Asynchronous job processing is recommended for
production workloads.

---

## 19. Python Backend Integration Example

    import os
    import httpx

    AI_BASE_URL = os.getenv(
        "AI_ENGINE_BASE_URL",
        "http://127.0.0.1:8000"
    )

    AI_SERVICE_KEY = os.environ["AI_SERVICE_API_KEY"]

    def generate_interview(payload: dict) -> dict:

        headers = {
            "Content-Type": "application/json",
            "X-API-Key": AI_SERVICE_KEY
        }

        response = httpx.post(
            f"{AI_BASE_URL}/api/v1/interview/generate",
            json=payload,
            headers=headers,
            timeout=180.0
        )

        response.raise_for_status()

        result = response.json()

        if not result.get("success"):
            raise RuntimeError(
                "AI interview generation failed"
            )

        return result

The caller must separately handle HTTP errors,
network failures and timeouts.

The backend must validate and persist successful
responses according to its business rules.

---

## 20. Node.js Backend Integration Example

    const AI_BASE_URL =
      process.env.AI_ENGINE_BASE_URL ||
      "http://127.0.0.1:8000";

    async function generateInterview(payload) {

      const apiKey = process.env.AI_SERVICE_API_KEY;

      if (!apiKey) {
        throw new Error("AI service key is missing");
      }

      const response = await fetch(
        `${AI_BASE_URL}/api/v1/interview/generate`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-API-Key": apiKey
          },
          body: JSON.stringify(payload),
          signal: AbortSignal.timeout(180000)
        }
      );

      const result = await response.json();

      if (!response.ok || !result.success) {
        throw new Error(
          "AI interview generation failed"
        );
      }

      return result;
    }

    module.exports = { generateInterview };

This example assumes a modern Node.js runtime with
built-in fetch and AbortSignal.timeout support.

These integration snippets are illustrative and have
not been executed against the actual HireIQ backend.

---

## 21. Interview Approval Lifecycle

The backend is responsible for authoritative interview
approval state.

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

Supported reopening behavior:

    approved -> pending_approval

An approved interview must be locked before candidate
question delivery.

The AI Engine includes stateless approval utilities
for integration reference.

There are no public approval or locking API endpoints
in the current Interview Intelligence API.

The backend must enforce:

- Recruiter identity and authorization.
- Tenant ownership.
- Approval permissions.
- Interview version integrity.
- Atomic state transitions.
- Question and configuration integrity.
- Candidate access permissions.

---

## 22. Candidate Data Protection

The complete AI response must never be sent directly
to candidates.

Candidate-facing question data should be restricted
to an explicit allowlist.

### Candidate Response Example

    {
      "question_number": 1,
      "total_questions": 3,
      "question": "Explain Python decorators with an example.",
      "estimated_time_minutes": 4
    }

Do not expose:

- Reference answers.
- Expected keywords.
- Evaluation criteria.
- Internal quality reports.
- Correction history.
- Provider information.
- Internal prompts.
- API credentials.
- Recruiter-only information.

---

## 23. Backend Persistence Recommendations

The backend should maintain:

- Interview identifier.
- Tenant identifier.
- Candidate identifier.
- Recruiter identifier.
- Candidate context.
- Interview configuration.
- Generated question list.
- Question ordering.
- Quality validation reports.
- Interview approval status.
- Interview version.
- Question integrity hash.
- Configuration integrity hash.
- Creation and modification timestamps.
- Approval and locking timestamps.

The database schema is owned by the backend team.

The AI Engine does not require direct access to the
HireIQ application database.

---

## 24. Security and Privacy

- Use HTTPS in deployed environments.
- Restrict network access to authorized services.
- Store credentials in secure environment configuration.
- Enforce tenant isolation at the backend.
- Validate candidate access before delivering questions.
- Avoid logging sensitive candidate information.
- Minimize personal information sent to AI providers.
- Review external provider data processing policies.
- Apply appropriate data retention controls.
- Never expose internal reference answers to candidates.

The current internal API key authenticates a service,
not an individual recruiter or candidate.

---

## 25. Integration Acceptance Checklist

- [ ] Backend can access AI Engine health endpoint.
- [ ] Readiness endpoint is operational.
- [ ] Service authentication is configured.
- [ ] Invalid service credentials are rejected.
- [ ] Interview generation requests succeed.
- [ ] Difficulty recommendations are processed.
- [ ] Question regeneration is integrated.
- [ ] Duplicate detection is integrated.
- [ ] Reference answer generation is integrated.
- [ ] Structured generation failures are handled.
- [ ] Quality warnings are visible to recruiters.
- [ ] Interview records are persisted.
- [ ] Recruiter approval is enforced.
- [ ] Interview locking is enforced.
- [ ] Candidate-facing fields are restricted.
- [ ] Backend request timeouts are configured.
- [ ] Tenant isolation is verified.
- [ ] Production deployment is validated.

---

## 26. Current Scope and Limitations

Implemented:

- Interview Intelligence APIs.
- Multi-provider model routing.
- Provider fallback.
- Semantic duplicate detection.
- Reference answer generation.
- Hybrid quality validation.
- Conditional intelligent correction.
- Request-scoped embedding caching.
- Internal service authentication.

Outside the current module scope:

- Candidate authentication.
- Database persistence.
- Interview scheduling.
- Production approval endpoints.
- Voice interviews.
- Candidate response evaluation.
- Frontend implementation.

Document Intelligence is handled as a separate
integration workstream.

Quality scores and semantic thresholds require
additional representative evaluation.

Production concurrency, deployment security and
large-workload performance remain to be validated.

---

## 27. API Contract Authority

The running FastAPI OpenAPI specification is the
authoritative machine-readable API contract.

Use:

    GET /openapi.json

The examples in this document explain integration
behavior and may omit optional response fields.

Any future API schema changes must be coordinated
between the AI/ML and backend teams.
