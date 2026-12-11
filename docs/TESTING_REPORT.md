
# HireIQ AI Engine
# Testing and Performance Evaluation Report

Organization: Arah Infotech
Module: Interview Intelligence
Version: 1.0.0
Report Date: 10 December 2026

---

## 1. Executive Summary

The HireIQ Interview Intelligence module has completed
local functional testing, automated regression testing,
hybrid quality validation, provider integration testing
and an initial live end-to-end API benchmark.

The latest offline verification recorded 120 successful
tests and assertions across three test executions,
with no reported failures.

The module demonstrated successful interview generation,
semantic duplicate detection, reference answer generation,
hybrid quality assessment, conditional correction,
provider fallback and structured API response delivery.

The implementation is ready for backend integration
review, subject to further deployment, security,
performance and representative accuracy validation.

---

## 2. Testing Objectives

The testing process was designed to verify:

- Correct interview question generation.
- Interview configuration validation.
- Difficulty distribution consistency.
- Mandatory question preservation.
- Personalized question inclusion.
- Reference answer generation.
- Semantic duplicate detection.
- Provider routing and fallback.
- Hybrid quality assessment.
- Intelligent question correction.
- Correction acceptance safeguards.
- Correction rollback behavior.
- API authentication.
- API request and response validation.
- Interview integrity utilities.
- Candidate-facing data protection.
- Embedding computation optimization.

---

## 3. Testing Environment

| Component | Configuration |
|-----------|---------------|
| Operating system | Windows |
| Programming language | Python 3.12.2 |
| API framework | FastAPI 0.165.2 |
| Testing framework | Pytest 9.2.0 |
| Validation framework | Pydantic 2.14.4 |
| PyTorch | 2.15.0 |
| Sentence Transformers | 6.3.0 |
| Embedding model | BAAI/bge-m3 |
| Embedding device | CPU |
| Gemini model | gemini-3.6-flash |
| Groq model | openai/gpt-oss-20b |
| Development environment | Visual Studio Code |
| Virtual environment | venv |

Testing used synthetic candidate and job description
data rather than production candidate records.

---

## 4. Testing Methodology

### 4.1 Functional Testing

Individual components were tested to verify their
expected behavior before pipeline integration.

### 4.2 Regression Testing

Previously implemented functionality was retested
after architectural and optimization changes.

### 4.3 Mock-Based Testing

Mock provider responses were used to test deterministic
behavior, failure scenarios and correction safeguards
without consuming external AI provider tokens.

### 4.4 Live Provider Testing

Selected tests used actual Gemini and Groq API
requests to verify provider communication and
real-world response processing.

### 4.5 Semantic Testing

BGE-M3 was executed locally to verify embedding
generation, semantic similarity and duplicate detection.

### 4.6 Failure Scenario Testing

Controlled failure conditions were introduced to
verify fallback, degraded operation, protected question
preservation and correction rollback.

---

## 5. Final Offline Verification Results

Verification date: 10 December 2026.

| Test Category | Passed | Failed |
|---------------|--------|--------|
| Intelligent question correction | 50 | 0 |
| FastAPI integration | 10 | 0 |
| Integrated interview pipeline | 22 | 0 |
| Hybrid quality validation | 20 | 0 |
| Approval manager utilities | 18 | 0 |
| Total | 120 | 0 |

Recorded check pass rate: 100%.

The 120 checks consist of 82 Pytest tests and
38 standalone validation assertions.

They were executed across three separate runs.

These results demonstrate successful behavior under
the tested conditions. They do not establish 100%
AI accuracy or complete software defect coverage.

No additional Gemini or Groq requests were required
for these final offline verification runs.

---

## 6. Regression Test Execution

Command:

    .\venv\Scripts\python.exe -m pytest test_question_corrector.py test_ai_api.py test_integrated_pipeline.py -q

Latest observed result:

    82 passed, 3 warnings in 42.46s

An earlier execution of the same combined suite
completed in 12.27 seconds.

Execution time varies with machine resources,
model initialization and test conditions.

---

## 7. Intelligent Question Correction Testing

Total tests: 50
Passed: 50
Failed: 0

Verified behaviors include:

- Correction eligibility validation.
- Mandatory question protection.
- Recruiter question protection.
- Immutable metadata preservation.
- Reference-only correction.
- Question and answer correction.
- Structured correction output validation.
- Duplicate detection.
- Minimum quality score enforcement.
- Minimum quality improvement enforcement.
- Technical verdict validation.
- Confidence-based acceptance.
- Primary-provider acceptance requirements.
- Rejection of fallback-only assessments.
- Rejection of incomplete validation.
- Preservation of original questions after failure.
- Bounded correction attempts.

The tests confirm that correction acceptance
safeguards operate under the supplied test scenarios.

---

## 8. FastAPI Integration Testing

Total tests: 10
Passed: 10
Failed: 0

Verified API operations:

- Service health.
- Service readiness.
- Missing authentication rejection.
- Invalid authentication rejection.
- Invalid request validation.
- Difficulty planning.
- Interview generation.
- Duplicate detection.
- Reference answer generation.
- Question regeneration.

The API integration suite uses mocked AI responses
where applicable.

Actual provider communication was evaluated separately
through live integration tests.

---

## 9. Integrated Pipeline Testing

Total tests: 22
Passed: 22
Failed: 0

| Scenario | Result |
|----------|--------|
| Normal pipeline execution | Passed |
| Quality validation disabled | Passed |
| Automatic correction disabled | Passed |
| Quality validation failure | Passed |
| Fallback-only assessment | Passed |
| Mixed-provider assessment | Passed |
| Incomplete validation | Passed |
| Critical quality issue | Passed |
| Correction failure | Passed |
| Successful correction | Passed |
| Rollback after incomplete validation | Passed |
| Rollback after critical issue | Passed |
| Rollback after fallback assessment | Passed |
| Rollback after exception | Passed |
| Rollback after low confidence | Passed |
| Rollback after missing confidence | Passed |
| Rollback after unresolved issues | Passed |
| Rollback after insufficient score | Passed |
| Rollback after identity mismatch | Passed |
| Rollback after missing assessment | Passed |
| Rollback after mixed providers | Passed |
| Rollback after incorrect answer verdict | Passed |

These tests primarily verify pipeline orchestration
and safety decisions using controlled responses.

---

## 10. Hybrid Quality Validation Testing

Total checks: 20
Passed: 20
Failed: 0

Command:

    .\venv\Scripts\python.exe test_hybrid_quality_validator.py

The test uses a saved two-question interview
and an existing technical assessment report.

### Observed Results

| Metric | Result |
|--------|--------|
| Questions evaluated | 2 |
| Deterministic validation | Completed |
| Semantic validation | Completed |
| Technical report integration | Completed |
| Overall quality score | 83.75/100 |
| Overall semantic similarity | 0.4823 |
| Questions flagged | 2 |
| Correction candidates | 1 |
| Assessment conflicts | 2 |
| Critical issues | 0 |
| Incomplete assessments | 0 |
| Additional LLM requests | 0 |

### Question-Level Results

| Question | Quality Score | Decision |
|----------|---------------|----------|
| Python dictionary fundamentals | 97.0 | Manual review |
| Machine learning debugging scenario | 70.5 | Targeted correction |

The second question referred to a Python script
that was not included in the question.

It also required more technical work than its
estimated four-minute duration reasonably allowed.

The hybrid validator correctly identified these
issues as correction signals.

The first question received weak semantic similarity
despite being relevant to the Python interview domain.

This demonstrated why semantic similarity should
remain advisory rather than automatically trigger
question replacement.

The saved technical assessment also missed a factual
nuance concerning modern Python dictionary ordering.

This demonstrates the limitations of AI-assisted
technical assessment.

---

## 11. Approval Manager Utility Testing

Total checks: 18
Passed: 18
Failed: 0

Command:

    .\venv\Scripts\python.exe test_approval_manager.py

| Test | Result |
|------|--------|
| Approval readiness | Passed |
| Submission for approval | Passed |
| Interview approval | Passed |
| Status permissions | Passed |
| Question tamper detection | Passed |
| Configuration tamper detection | Passed |
| Question order integrity | Passed |
| Reference answer integrity | Passed |
| Interview reopening | Passed |
| Interview reapproval | Passed |
| Interview locking | Passed |
| Candidate data protection | Passed |
| Invalid lifecycle transitions | Passed |
| Premature candidate access | Passed |
| Missing reference answers | Passed |
| Missing question validation | Passed |
| Warning acknowledgement | Passed |
| Original question preservation | Passed |

### Observed Results

- Interview questions: 8
- Reference answer coverage: 100%
- Exact duplicates: 0
- Potential duplicates: 0
- High semantic overlap: 0
- Final approval status: locked
- Gemini/Groq API requests: 0

The warning acknowledgement test intentionally
simulated degraded semantic duplicate detection.

The resulting warning messages were expected
and did not indicate an unexpected test failure.

These tests validate stateless approval utilities.

Actual database persistence, authorization,
tenant isolation and lifecycle enforcement
remain backend responsibilities.

---

## 12. Initial Live API Benchmark

The initial live API benchmark was conducted
before the complete quality intelligence pipeline
was integrated.

| Metric | Observed Result |
|--------|-----------------|
| Generated questions | 2 |
| HTTP status | 200 |
| End-to-end latency | 9.36 seconds |
| AI generation latency | 3.98 seconds |
| Reported generation tokens | 4973 |
| Primary generation provider | Groq |
| Reference answer coverage | 100% |
| Final status | completed |

The benchmark verified successful provider
communication and structured API response delivery.

Subsequent manual inspection identified technical
and structural issues in the generated content.

These findings motivated the implementation of
the hybrid quality validation architecture.

---

## 13. Technical Assessment Optimization

The original technical assessment prompt was
compared with an optimized prompt using the
same two-question development fixture.

| Metric | Original | Optimized |
|--------|----------|-----------|
| Provider | Gemini | Gemini |
| Assessment latency | 56.91s | 24.25s |
| Reported tokens | 6036 | 5113 |
| Questions assessed | 2 | 2 |
| Overall quality score | 83.75 | 83.75 |

### Observed Improvements

- Latency reduction: 57.39%
- Reported token reduction: 15.29%

Optimization techniques included:

- More focused technical assessment instructions.
- Compact structured prompts.
- Removal of unnecessary suggestion generation.
- Reduced redundant candidate context.
- Concise assessment summaries.
- Explicit technical claim verification instructions.

The optimized assessment identified the Python
dictionary ordering issue missed by the original
assessment.

However, it still missed certain technical nuances
in the machine learning reference answer.

The benchmark demonstrates promising optimization
results for a small fixture, not general model
accuracy or performance guarantees.

---

## 14. Technical Provider Comparison

Gemini and Groq were evaluated using the same
small technical assessment workload.

| Metric | Gemini Optimized | Groq |
|--------|------------------|------|
| Assessment latency | 24.25s | 2.24s |
| Reported tokens | 5113 | 3522 |
| Overall quality score | 83.75 | 100.0 |

Groq produced substantially faster assessments
but assigned maximum scores to both questions,
despite previously identified content issues.

Based on this limited development experiment:

- Gemini remains the primary technical assessor.
- Groq remains available as a fallback.
- Fallback assessments remain advisory.
- Fallback-only or mixed-provider assessments
  cannot authorize automatic correction acceptance.

This decision is provisional and should be
revisited using a representative evaluation dataset.

---

## 15. Intelligent Correction Live Benchmark

A separate live correction benchmark was performed
using a previously flagged machine learning question.

| Metric | Earlier Run | Optimized Run |
|--------|-------------|---------------|
| Correction latency | 61.73s | 37.14s |
| Reported tokens | 8818 | 11615 |
| Original quality score | 70.5 | 70.5 |
| Corrected quality score | 95.0 | 96.75 |
| Correction attempts | 1 | 2 |

Observed latency reduction: 39.83%.

Reported token consumption increased by 31.72%.

The optimized run required an additional attempt
after immutable metadata validation rejected
the first generated correction.

The earlier run used Groq fallback for technical
reassessment.

The later run used Gemini for correction acceptance.

Subsequent improvements moved immutable metadata
reconstruction into deterministic Python logic.

The earlier and optimized runs are not strictly
controlled performance comparisons because provider
behavior and acceptance conditions differed.

The final metadata reconstruction and integrated
rollback safeguards were verified through regression
testing, but have not been fully benchmarked through
a representative live correction workload.

---

## 16. Final Integrated Live API Benchmark

The complete interview generation pipeline was
tested through the FastAPI generation endpoint.

Endpoint:

    POST /api/v1/interview/generate

Workload:

- Two AI-generated interview questions.
- One easy question.
- One medium question.
- Python interview domain.
- Reference answers enabled.
- Duplicate detection enabled.
- Hybrid quality validation enabled.
- Automatic correction enabled.
- Cold embedding model initialization.

### Benchmark Results

| Metric | Observed Result |
|--------|-----------------|
| HTTP status | 200 |
| Pipeline success | True |
| End-to-end latency | 18.37s |
| Internal pipeline time | 18.32s |
| Question generation | 3.20s |
| Initial duplicate detection | 7.49s |
| Hybrid quality validation | 7.63s |
| Embedding model initialization | 4.54s |
| Generated questions | 2 |
| Reference answer coverage | 100% |
| AI-assessed quality score | 94.12/100 |
| Generation tokens | 4251 |
| Quality assessment tokens | 3623 |
| Reported pipeline tokens | 7874 |
| Automatic corrections applied | 0 |
| Final status | review_required |
| Approval status | pending_approval |

Embedding initialization time is included within
the relevant pipeline stage and must not be added
again to total latency.

The final pipeline completed successfully.

Both generated questions were flagged for contextual
review because semantic similarity conflicted with
the LLM relevance assessment.

No question was eligible for automatic correction
during this particular live run.

### Saved Response Verification

The original benchmark script encountered a display
error after successfully saving the API response.

The error was caused by attempting to access enum
value attributes on fields already represented
as strings.

The display code was corrected.

The saved API response subsequently passed all
11 offline verification checks.

No additional provider requests were required.

The original benchmark summary file was not
produced during that execution because of the
display error.

---

## 17. Embedding Cache Performance

The request-scoped embedding cache was evaluated
during the final integrated live benchmark.

| Metric | Observed Result |
|--------|-----------------|
| Requested text embeddings | 9 |
| Actual embedding computations | 5 |
| Cache hits | 4 |
| Computations avoided | 4 |
| Computation savings | 44.44% |
| Remaining cache entries after request | 0 |

Calculation:

    Computation savings =
        (9 - 5) / 9 * 100

    Computation savings = 44.44%

The cache successfully avoided repeated embedding
computations and cleared request-local entries
after request completion.

These savings do not represent a 44.44% reduction
in overall application latency.

Concurrent request isolation and production cache
performance require further testing.

---

## 18. Pipeline Performance Comparison

| Metric | Initial API | Final Integrated API |
|--------|-------------|----------------------|
| Questions | 2 | 2 |
| End-to-end latency | 9.36s | 18.37s |
| Reported tokens | 4973 | 7874 |
| Hybrid quality assessment | No | Yes |
| Conditional correction | No | Yes |
| Embedding request cache | No | Yes |
| Recruiter review signals | Basic | Enhanced |

The final pipeline performs additional quality
assessment and safety operations.

Consequently, its observed latency and reported
token usage are higher than the initial generation
pipeline.

The additional processing provides more detailed
quality signals and correction safeguards.

The two runs used different generated questions
and are not controlled performance comparisons.

---

## 19. Security and Configuration Verification

### Environment Configuration

| Check | Result |
|-------|--------|
| Expected configuration fields | 36 |
| Provided configuration fields | 36 |
| Missing fields | 0 |
| Unknown fields | 0 |
| Credentials in example template | 0 |

### Dependency Verification

Command:

    .\venv\Scripts\python.exe -m pip check

Result:

    No broken requirements found.

The requirements file matches the installed
development environment package list.

### Git Exclusion Verification

Verified ignored paths:

- .env
- venv/
- .venv/
- models/
- logs/

Generated benchmark outputs and temporary update
scripts are also covered by exclusion rules.

A complete source-code secret audit has not yet
been performed.

### API Contract Verification

The OpenAPI specification was successfully exported
from the running application definition.

Total documented paths: 8.

- Five Interview Intelligence endpoints.
- Two monitoring endpoints.
- One root endpoint.

---

## 20. Permanent Test Fixtures

Synthetic regression inputs are preserved under:

    tests/fixtures/

Fixture files:

- interview_generation_baseline.json
- technical_quality_baseline.json
- hybrid_quality_baseline.json
- approval_interview_baseline.json

Permanent fixtures separate regression inputs from
generated benchmark outputs.

The relevant tests were updated to use these
fixture paths and passed local verification.

Clean-repository execution without the original
generated reports remains to be independently tested.

---

## 21. Known Warnings

### Pydantic Deprecation Warnings

Deprecated str_strip_whitespace arguments are
present in Field definitions at the following
observed source locations:

- app/schemas/interview.py:145
- app/schemas/interview.py:180
- app/schemas/interview.py:501

These warnings did not cause test failures.

The affected definitions should be reviewed
before a future Pydantic major-version upgrade.

### Pytest Asyncio Warning

The default asynchronous fixture loop scope
has not been explicitly configured.

This should be addressed during future
test infrastructure maintenance.

### Hugging Face Authentication Warning

The embedding model loader may contact the
Hugging Face Hub without authentication.

This can result in lower download rate limits.

The warning did not prevent successful
embedding model initialization.

Production model retrieval and offline loading
should be configured explicitly.

---

## 22. Known Quality Limitations

The testing process identified the following
limitations:

- Semantic relevance thresholds can incorrectly
  flag valid technical questions.
- LLM assessments can overlook factual errors.
- LLM confidence is not independently calibrated.
- Quality scores are not verified accuracy metrics.
- Generated reference answers may contain omissions.
- Time estimates may be unsuitable for complex tasks.
- Provider fallback can change assessment behavior.
- Multilingual quality requires further evaluation.

For example, the final live benchmark contained
a reference answer that did not fully qualify
the hashability requirements of Python tuples.

The technical assessor did not flag this nuance.

Recruiter review remains necessary even when
the AI-assessed quality score is high.

---

## 23. Test Execution Instructions

### Offline Regression Suite

    .\venv\Scripts\python.exe -m pytest test_question_corrector.py test_ai_api.py test_integrated_pipeline.py -q

### Hybrid Quality Validation

    .\venv\Scripts\python.exe test_hybrid_quality_validator.py

### Approval Manager Utilities

    .\venv\Scripts\python.exe test_approval_manager.py

### Live End-to-End API Benchmark

    .\venv\Scripts\python.exe test_final_live_pipeline.py

Live tests require authorized provider credentials
and consume provider API tokens.

Do not run all root-level test scripts indiscriminately.

Some development scripts execute live provider
operations during module import or direct execution.

Use the explicitly documented offline commands
when performing routine regression verification.

---

## 24. Pending Production Testing

| Test Area | Status |
|-----------|--------|
| Local functional testing | Completed |
| Automated regression testing | Completed |
| Hybrid quality validation | Completed |
| Initial live API testing | Completed |
| Local correction testing | Completed |
| Integrated correction safety tests | Completed with mocks |
| Representative live integrated correction | Pending |
| Large interview workload testing | Pending |
| Concurrent request testing | Pending |
| Production load testing | Pending |
| Clean-environment installation | Pending |
| Complete security audit | Pending |
| Multilingual accuracy evaluation | Pending |
| Backend integration testing | Pending |
| Production deployment validation | Pending |

---

## 25. Recommendations

Before production deployment:

1. Validate the API contract with the backend team.
2. Evaluate representative interview datasets.
3. Calibrate semantic relevance thresholds.
4. Establish independent technical accuracy metrics.
5. Benchmark larger interview configurations.
6. Test concurrent request behavior.
7. Verify live integrated correction and rollback.
8. Complete a source-code security audit.
9. Verify clean-environment installation.
10. Establish provider usage and billing controls.
11. Validate backend approval and persistence workflows.
12. Implement production monitoring.
13. Evaluate asynchronous job processing.

---

## 26. Final Testing Conclusion

The HireIQ Interview Intelligence module successfully
completed its planned local functional development
and offline regression verification.

The latest offline verification recorded:

    Total checks: 120
    Passed: 120
    Failed: 0

The final live API benchmark demonstrated successful
two-question interview generation in 18.37 seconds,
with an AI-assessed quality score of 94.12/100.

Request-scoped embedding caching avoided 44.44%
of embedding computations in that workload.

The results support proceeding with backend
integration review.

They do not establish production readiness,
independently verified AI accuracy or guaranteed
performance across larger workloads.

Further representative evaluation, security
validation and deployment testing are required.
