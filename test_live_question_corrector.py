
"""
HireIQ AI Engine
Live Question Correction Performance Benchmark

Uses real AI providers and semantic embeddings.

Measures:
- Correction execution time
- Token consumption
- Quality score improvement
- Provider usage
- Question integrity
- Correction acceptance safety

This script makes live AI API requests.
"""

import json
import time
import hashlib

from pathlib import Path
from datetime import datetime, timezone

from app.schemas.interview import (
    InterviewQuestion,
    QuestionGenerationRequest,
)

from app.core.model_router import model_router

from app.interview_intelligence.question_corrector import (
    question_corrector,
)

from test_ai_api import request_data


ROOT = Path(__file__).resolve().parent

INPUT_FILE = ROOT / "tests" / "fixtures" / "interview_generation_baseline.json"

QUALITY_FILE = ROOT / "tests" / "fixtures" / "hybrid_quality_baseline.json"

OUTPUT_FILE = ROOT / "live_question_correction_output.json"


# ==========================================================
# PERFORMANCE BASELINE
# ==========================================================

BASELINE_TIME_SECONDS = 61.73

BASELINE_TOKENS = 8818

TARGET_TIME_SECONDS = 30.0

TARGET_TOKENS = 6200


# ==========================================================
# UTILITIES
# ==========================================================

def load_json(path):

    if not path.is_file():

        raise FileNotFoundError(
            f"Required file not found: {path.name}"
        )

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def question_hash(question):

    serialized = json.dumps(
        question.model_dump(mode="json"),
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def print_heading(title):

    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


# ==========================================================
# LIVE BENCHMARK
# ==========================================================

def main():

    print_heading(
        "HireIQ - Live Question Correction Benchmark"
    )

    print(
        "Mode: LIVE AI PROVIDER EXECUTION"
    )

    print(
        "Mocking enabled: False"
    )

    # ------------------------------------------------------
    # 1. VERIFY PROVIDER ROUTING
    # ------------------------------------------------------

    routing = model_router.get_routing_table()

    technical_routing = routing[
        "technical_quality_assessment"
    ]

    print_heading("1. Provider Configuration")

    print(
        "Technical assessment:",
        technical_routing,
    )

    print(
        "Question correction:",
        routing["custom_questions"],
    )

    if technical_routing.get(
        "primary_provider"
    ) != "gemini":

        raise RuntimeError(
            "Gemini must be the primary technical "
            "assessment provider."
        )

    if routing["custom_questions"].get(
        "primary_provider"
    ) != "gemini":

        raise RuntimeError(
            "Gemini must be the primary correction provider."
        )

    # ------------------------------------------------------
    # 2. LOAD ORIGINAL INTERVIEW
    # ------------------------------------------------------

    print_heading("2. Loading Benchmark Data")

    request = QuestionGenerationRequest.model_validate(
        request_data
    )

    original_output = load_json(INPUT_FILE)

    hybrid_report = load_json(QUALITY_FILE)

    questions = [
        InterviewQuestion.model_validate(item)
        for item in original_output["questions"]
    ]

    original_hashes = [
        question_hash(question)
        for question in questions
    ]

    original_questions = [
        question.model_dump(mode="json")
        for question in questions
    ]

    if not hybrid_report.get("success"):

        raise RuntimeError(
            "Original hybrid validation did not complete."
        )

    assessments = hybrid_report["question_results"]

    if len(assessments) != len(questions):

        raise RuntimeError(
            "Hybrid assessment count mismatch."
        )

    for index, assessment in enumerate(assessments):

        if assessment["question_index"] != index:

            raise RuntimeError(
                "Hybrid assessment index mismatch."
            )

        if assessment["question"] != questions[index].question:

            raise RuntimeError(
                "Hybrid assessment question mismatch."
            )

    eligible_indices = [
        index
        for index, question in enumerate(questions)
        if question_corrector._check_eligibility(
            question,
            assessments[index],
        )[0]
    ]

    print("Total questions:", len(questions))

    print("Eligible correction indices:", eligible_indices)

    print(
        "Original overall quality score:",
        hybrid_report.get("overall_quality_score"),
    )

    if not eligible_indices:

        raise RuntimeError(
            "No eligible questions available for benchmarking."
        )

    # ------------------------------------------------------
    # 3. EXECUTE LIVE CORRECTION
    # ------------------------------------------------------

    print_heading("3. Executing Live AI Correction")

    print(
        "Maximum selected corrections: 1"
    )

    print(
        "Maximum attempts per correction:",
        question_corrector.MAX_ATTEMPTS,
    )

    print(
        "Live AI requests will now be made."
    )

    start = time.perf_counter()

    result = question_corrector.correct_interview(
        request=request,
        questions=questions,
        hybrid_report=hybrid_report,
        approval_status="draft",
        max_corrections=1,
    )

    elapsed = round(
        time.perf_counter() - start,
        2,
    )

    # ------------------------------------------------------
    # 4. SAVE RAW RESULT
    # ------------------------------------------------------

    OUTPUT_FILE.write_text(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(
        "\nRaw benchmark output saved:",
        OUTPUT_FILE.name,
    )

    # ------------------------------------------------------
    # 5. PERFORMANCE MEASUREMENTS
    # ------------------------------------------------------

    print_heading("4. Performance Results")

    tokens = result.get(
        "reported_total_tokens",
        0,
    )

    latency_reduction = round(
        (
            (BASELINE_TIME_SECONDS - elapsed)
            / BASELINE_TIME_SECONDS
        ) * 100,
        2,
    )

    token_reduction = round(
        (
            (BASELINE_TOKENS - tokens)
            / BASELINE_TOKENS
        ) * 100,
        2,
    )

    print("Success:", result["success"])

    print("Status:", result["status"])

    print("Execution time:", elapsed, "seconds")

    print("Reported tokens:", tokens)

    print("Providers used:", result["providers_used"])

    print(
        "Attempted corrections:",
        result["attempted_corrections"],
    )

    print(
        "Successful corrections:",
        result["successful_corrections"],
    )

    print(
        "Failed corrections:",
        result["failed_corrections"],
    )

    print(
        "Corrected indices:",
        result["corrected_indices"],
    )

    print(
        "Failed indices:",
        result["failed_indices"],
    )

    print(
        "Latency reduction:",
        latency_reduction,
        "%",
    )

    print(
        "Reported token reduction:",
        token_reduction,
        "%",
    )

    # ------------------------------------------------------
    # 6. QUESTION CORRECTION DETAILS
    # ------------------------------------------------------

    print_heading("5. Correction Quality Details")

    for correction in result.get(
        "correction_history",
        [],
    ):

        print(
            "\nQuestion index:",
            correction["question_index"],
        )

        print(
            "Correction strategy:",
            correction["correction_strategy"],
        )

        print(
            "Correction status:",
            correction["status"],
        )

        print(
            "Original score:",
            correction["original_quality_score"],
        )

        print(
            "Corrected score:",
            correction["corrected_quality_score"],
        )

        print(
            "Quality improvement:",
            correction["quality_score_improvement"],
        )

        print(
            "Attempts:",
            correction["attempts"],
        )

        print(
            "Original question:",
            correction["original_question"]["question"],
        )

        corrected = correction.get(
            "corrected_question"
        )

        if corrected:

            print(
                "Corrected question:",
                corrected["question"],
            )

            print(
                "Corrected reference answer:",
                corrected.get("reference_answer"),
            )

        for attempt in correction.get(
            "attempt_history",
            [],
        ):

            print(
                "\nAttempt:",
                attempt["attempt"],
            )

            print(
                "Attempt status:",
                attempt["status"],
            )

            print(
                "Attempt errors:",
                attempt.get("errors", []),
            )

            revalidation = attempt.get(
                "revalidation",
                {},
            )

            if revalidation:

                print(
                    "Revalidation providers:",
                    revalidation.get("providers_used"),
                )

                print(
                    "Revalidation score:",
                    revalidation.get("overall_quality_score"),
                )

        print(
            "Warnings:",
            correction.get("warnings", []),
        )

        print(
            "Errors:",
            correction.get("errors", []),
        )

    # ------------------------------------------------------
    # 7. INTEGRITY AND SAFETY VERIFICATION
    # ------------------------------------------------------

    print_heading("6. Integrity and Safety Verification")

    updated_questions = [
        InterviewQuestion.model_validate(item)
        for item in result["questions"]
    ]

    corrected_indices = set(
        result["corrected_indices"]
    )

    failed_indices = set(
        result["failed_indices"]
    )

    immutable_fields = [
        "domain",
        "difficulty",
        "category",
        "source",
        "mandatory",
        "estimated_time_minutes",
    ]

    checks = {
        "Question count preserved": (
            len(updated_questions) == len(questions)
        ),

        "Original input unchanged": (
            [
                question.model_dump(mode="json")
                for question in questions
            ] == original_questions
        ),

        "Maximum correction limit respected": (
            result["attempted_corrections"] <= 1
        ),

        "Only eligible questions corrected": (
            corrected_indices.issubset(
                set(eligible_indices)
            )
        ),

        "Recruiter review required": (
            result.get("review_required") is True
        ),

        "Final validation required": (
            result.get("final_validation_required") is True
        ),

        "No unsupported technical verification claim": (
            result.get("technical_accuracy_verified")
            is False
        ),

        "Corrected and failed indices disjoint": (
            not corrected_indices.intersection(
                failed_indices
            )
        ),
    }

    if len(updated_questions) == len(questions):

        checks["Unselected questions unchanged"] = all(
            question_hash(updated_questions[index])
            == original_hashes[index]
            for index in range(len(questions))
            if index not in corrected_indices
        )

        checks["Protected questions unchanged"] = all(
            question_hash(updated_questions[index])
            == original_hashes[index]
            for index, question in enumerate(questions)
            if question_corrector._is_protected(question)
        )

        checks["Failed corrections retain originals"] = all(
            question_hash(updated_questions[index])
            == original_hashes[index]
            for index in failed_indices
        )

        checks["Immutable metadata preserved"] = all(
            getattr(questions[index], field)
            == getattr(updated_questions[index], field)
            for index in range(len(questions))
            for field in immutable_fields
        )

        checks["Accepted corrections changed content"] = all(
            question_hash(updated_questions[index])
            != original_hashes[index]
            for index in corrected_indices
        )

    accepted_history = [
        correction
        for correction in result.get(
            "correction_history",
            [],
        )
        if correction["success"]
    ]

    checks["Accepted corrections meet quality threshold"] = all(
        correction["corrected_quality_score"] >= 85
        for correction in accepted_history
    )

    checks["Accepted corrections improve quality"] = all(
        correction["quality_score_improvement"] >= min(
            question_corrector.MIN_SCORE_IMPROVEMENT,
            100 - correction["original_quality_score"],
        )
        for correction in accepted_history
    )

    checks["Accepted corrections use Gemini revalidation"] = all(
        any(
            attempt.get("status") == "accepted"
            and "gemini" in attempt.get(
                "revalidation",
                {},
            ).get("providers_used", [])
            for attempt in correction["attempt_history"]
        )
        for correction in accepted_history
    )

    passed = sum(
        bool(value)
        for value in checks.values()
    )

    for name, passed_check in checks.items():

        print(
            f"[{'PASS' if passed_check else 'FAIL'}] {name}"
        )

    print(
        f"\nIntegrity checks: {passed}/{len(checks)} passed"
    )

    # ------------------------------------------------------
    # 8. BENCHMARK SUMMARY
    # ------------------------------------------------------

    print_heading("7. Benchmark Summary")

    accepted_correction = bool(
        result["success"]
        and result["successful_corrections"] == 1
    )

    performance_targets = {
        "latency_target_met": (
            accepted_correction
            and elapsed <= TARGET_TIME_SECONDS
        ),

        "token_target_met": (
            accepted_correction
            and 0 < tokens <= TARGET_TOKENS
        ),
    }

    summary = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "benchmark_type": "live_question_correction",

        "mocked": False,

        "accepted_correction": accepted_correction,

        "status": result["status"],

        "execution_time_seconds": elapsed,

        "reported_total_tokens": tokens,

        "baseline_time_seconds": BASELINE_TIME_SECONDS,

        "baseline_tokens": BASELINE_TOKENS,

        "latency_reduction_percentage": latency_reduction,

        "reported_token_reduction_percentage": token_reduction,

        "providers_used": result["providers_used"],

        "successful_corrections": (
            result["successful_corrections"]
        ),

        "integrity_checks": checks,

        "integrity_checks_passed": passed,

        "integrity_checks_total": len(checks),

        "performance_targets": performance_targets,

        "comparison_limitations": [
            "Single live benchmark run.",
            "Reported tokens may exclude failed provider calls.",
            "Previous benchmark accepted Groq-only revalidation.",
            "Quality scores are not independently calibrated.",
        ],
    }

    summary_file = (
        ROOT
        / "live_question_correction_benchmark.json"
    )

    summary_file.write_text(
        json.dumps(
            summary,
            indent=4,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(
        "Benchmark summary saved:",
        summary_file.name,
    )

    print(
        "Latency target:",
        "MET"
        if performance_targets["latency_target_met"]
        else "NOT MET",
    )

    print(
        "Token target:",
        "MET"
        if performance_targets["token_target_met"]
        else "NOT MET",
    )

    if not all(checks.values()):

        print(
            "\nBENCHMARK FAILED: Integrity violation."
        )

        return 1

    if not accepted_correction:

        print(
            "\nBENCHMARK INCONCLUSIVE: "
            "No correction was accepted."
        )

        print(
            "The original question has been retained."
        )

        return 2

    print(
        "\nLIVE CORRECTION BENCHMARK COMPLETED"
    )

    return 0


if __name__ == "__main__":

    raise SystemExit(main())
