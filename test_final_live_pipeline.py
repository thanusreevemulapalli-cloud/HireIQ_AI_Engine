
import json
import time
from pathlib import Path
from datetime import datetime, timezone

from test_ai_api import (
    client,
    HEADERS,
    request_data,
)

from app.schemas.api import (
    InterviewGenerationAPIResponse,
)

from app.core.embedding_service import embedding_service


ROOT = Path(__file__).resolve().parent

OUTPUT = ROOT / "final_live_pipeline_output.json"

BENCHMARK = ROOT / "final_pipeline_benchmark.json"


print("=" * 65)
print("HIREIQ - FINAL LIVE AI PIPELINE BENCHMARK")
print("=" * 65)

print("\nPipeline stages:")
print("1. Difficulty planning")
print("2. AI question generation")
print("3. Semantic duplicate detection")
print("4. Reference answer enrichment")
print("5. Hybrid quality validation")
print("6. Conditional intelligent correction")
print("7. Final quality reassessment")
print("8. API response validation")

print("\nStarting live API request...\n")

start = time.perf_counter()

response = client.post(
    "/api/v1/interview/generate",
    headers=HEADERS,
    json={
        "request": request_data,
        "auto_regenerate_duplicates": True,
        "enrich_reference_answers": True,
    },
)

elapsed = time.perf_counter() - start

data = response.json()

OUTPUT.write_text(
    json.dumps(data, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

print("\n" + "=" * 65)
print("LIVE API RESPONSE")
print("=" * 65)

print("HTTP status:", response.status_code)
print("Total elapsed seconds:", round(elapsed, 2))

assert response.status_code == 200, data

validated = InterviewGenerationAPIResponse.model_validate(
    data
)

quality = data.get("quality_validation") or {}

correction = data.get("quality_correction") or {}

initial_quality = quality.get("initial_report") or {}

final_quality = quality.get("final_report") or {}

correction_report = correction.get("report") or {}

print("\nPIPELINE SUMMARY")

for key in [
    "success",
    "status",
    "approval_status",
    "total_questions",
    "expected_questions",
    "ai_question_count",
    "manual_question_count",
    "difficulty_distribution",
    "estimated_duration_minutes",
    "providers_used",
    "quality_review_required",
    "semantic_review_required",
    "reference_review_required",
    "recruiter_approval_required",
    "generation_and_regeneration_tokens",
    "quality_validation_tokens",
    "quality_correction_tokens",
    "reported_pipeline_tokens",
    "processing_time_ms",
]:

    print(f"{key}: {data.get(key)}")


print("\nQUALITY VALIDATION")

print(
    "Initial quality score:",
    initial_quality.get("overall_quality_score"),
)

print(
    "Final quality score:",
    final_quality.get("overall_quality_score"),
)

print(
    "Initial validation status:",
    initial_quality.get("status"),
)

print(
    "Final validation status:",
    final_quality.get("status"),
)

print(
    "Validation providers:",
    initial_quality.get("providers_used"),
)

print(
    "Correction candidates:",
    initial_quality.get("regeneration_indices"),
)


print("\nINTELLIGENT CORRECTION")

print("Enabled:", correction.get("enabled"))

print(
    "Maximum corrections:",
    correction.get("maximum_corrections"),
)

print(
    "Successful corrections:",
    correction_report.get("successful_corrections", 0),
)

print(
    "Correction applied:",
    correction_report.get("applied", False),
)

print(
    "Correction status:",
    correction_report.get("status", "not_attempted"),
)


print("\nSTAGE TIMINGS")

for stage, milliseconds in data.get(
    "stage_timings", {}
).items():

    print(
        f"{stage}: "
        f"{milliseconds / 1000:.2f} seconds"
    )


print("\nEMBEDDING CACHE STATISTICS")

cache_stats = embedding_service.get_cache_stats()

for key, value in cache_stats.items():

    print(f"{key}: {value}")


print("\n" + "=" * 65)
print("FINAL INTERVIEW QUESTIONS")
print("=" * 65)

for index, question in enumerate(
    validated.questions, start=1
):

    print(f"\nQUESTION {index}")

    print("Domain:", question.domain)
    print("Difficulty:", question.difficulty)
    print("Category:", question.category)
    print("Source:", question.source)
    print("Time:", question.estimated_time_minutes)

    print("\nQuestion:")
    print(question.question)

    print("\nReference answer:")
    print(question.reference_answer)

    print("\nEvaluation criteria:")

    for criterion in question.evaluation_criteria:

        print("-", criterion)


print("\nWARNINGS")

for warning in data.get("warnings", []):

    print("-", warning)

print("\nERRORS")

for error in data.get("errors", []):

    print("-", error)


print("\n" + "=" * 65)
print("AUTOMATED LIVE VALIDATION")
print("=" * 65)

checks = {
    "Pipeline succeeded":
        validated.success is True,

    "Question count preserved":
        validated.total_questions == 2
        and len(validated.questions) == 2,

    "Difficulty distribution preserved":
        data.get("difficulty_distribution")
        == {"easy": 1, "medium": 1, "hard": 0},

    "Reference answers available":
        all(
            (q.reference_answer or "").strip()
            for q in validated.questions
        ),

    "Quality validation enabled":
        quality.get("enabled") is True,

    "Recruiter approval required":
        validated.recruiter_approval_required is True,

    "Approval status preserved":
        validated.approval_status == "pending_approval",

    "Provider usage recorded":
        bool(validated.providers_used),

    "Correction limit respected":
        correction_report.get(
            "successful_corrections", 0
        ) <= 1,

    "Technical accuracy not falsely certified":
        quality.get("technical_accuracy_verified")
        is False,

    "Request cache released":
        cache_stats.get("scope_active") is False
        and cache_stats.get("current_cache_entries") == 0,

    "Quality degradation requires review":
        (
            initial_quality.get("validation_completed")
            is True
            and set(
                initial_quality.get("providers_used", [])
            ) == {"gemini"}
        )
        or data.get("quality_review_required") is True,
}

passed = 0

for name, result in checks.items():

    if result:
        passed += 1

    print(
        f"[{'PASS' if result else 'FAIL'}] {name}"
    )


benchmark = {
    "timestamp": datetime.now(
        timezone.utc
    ).isoformat(),

    "http_status": response.status_code,

    "elapsed_seconds": round(elapsed, 3),

    "pipeline_status": data.get("status"),

    "total_questions": data.get("total_questions"),

    "providers_used": data.get("providers_used"),

    "quality_validation_completed":
        initial_quality.get("validation_completed"),

    "initial_quality_score":
        initial_quality.get("overall_quality_score"),

    "final_quality_score":
        final_quality.get("overall_quality_score"),

    "correction_applied":
        correction_report.get("applied", False),

    "reported_pipeline_tokens":
        data.get("reported_pipeline_tokens"),

    "stage_timings":
        data.get("stage_timings"),

    "embedding_cache":
        cache_stats,

    "passed_checks": passed,

    "total_checks": len(checks),

    "checks": checks,

    "warnings": data.get("warnings", []),

    "errors": data.get("errors", []),
}

BENCHMARK.write_text(
    json.dumps(
        benchmark,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)

print("\n" + "=" * 65)

print(f"RESULT: {passed}/{len(checks)} checks passed")

print("Response saved:", OUTPUT.name)
print("Benchmark saved:", BENCHMARK.name)

print("=" * 65)

assert all(checks.values()), (
    "One or more live validation checks failed."
)
