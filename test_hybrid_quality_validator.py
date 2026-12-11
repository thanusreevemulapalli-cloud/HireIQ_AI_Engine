
import json
from pathlib import Path
from copy import deepcopy

from test_ai_api import request_data

from app.schemas.interview import (
    InterviewQuestion,
    QuestionGenerationRequest,
)

from app.interview_intelligence.quality_validator import (
    quality_validator,
)

from app.interview_intelligence.semantic_validator import (
    semantic_validator,
)

from app.interview_intelligence.hybrid_quality_validator import (
    hybrid_quality_validator,
)


def main():

    print("=" * 65)
    print("HIREIQ - HYBRID QUALITY VALIDATION TEST")
    print("=" * 65)

    request = QuestionGenerationRequest.model_validate(
        request_data
    )

    # Load previously generated questions.

    data = json.loads(
        (Path(__file__).resolve().parent / "tests" / "fixtures" / "interview_generation_baseline.json").read_text(
            encoding="utf-8"
        )
    )

    questions = [
        InterviewQuestion.model_validate(question)
        for question in data["questions"]
    ]

    original_questions = [
        question.model_dump(mode="json")
        for question in questions
    ]

    # Reuse existing LLM assessment.
    # No additional Gemini or Groq requests.

    technical_report = json.loads(
        (Path(__file__).resolve().parent / "tests" / "fixtures" / "technical_quality_baseline.json").read_text(
            encoding="utf-8"
        )
    )

    assert technical_report["success"]

    assert len(
        technical_report["question_results"]
    ) == len(questions)

    # Verify report alignment.

    for item in technical_report["question_results"]:

        index = item["question_index"]

        assert 0 <= index < len(questions)

        assert (
            item["question"]
            == questions[index].question
        ), "Technical report question mismatch"

    print("\nQuestions loaded:", len(questions))
    print("Existing technical report loaded.")
    print("Additional LLM requests: 0")

    # ==================================================
    # STAGE 1: DETERMINISTIC SCREENING
    # ==================================================

    print("\n[1/3] Running deterministic screening...")

    deterministic_report = (
        quality_validator.validate_questions(
            questions=questions,
            require_reference_answers=(
                request.configuration.preferences
                .include_reference_answers
            ),
        )
    )

    assert deterministic_report["success"]

    print(
        "Flagged questions:",
        deterministic_report["flagged_questions"],
    )

    # ==================================================
    # STAGE 2: SEMANTIC VALIDATION
    # ==================================================

    print("\n[2/3] Running BGE-M3 semantic validation...")

    semantic_report = (
        semantic_validator.validate_questions(
            questions=questions,
            candidate_context=request.candidate_context,
            configuration=request.configuration,
        )
    )

    assert semantic_report["success"]

    print(
        "Overall semantic similarity:",
        semantic_report["overall_semantic_similarity"],
    )

    # ==================================================
    # STAGE 3: HYBRID VALIDATION
    # ==================================================

    print("\n[3/3] Combining validation reports...")

    def combine(
        selected_questions=questions,
        selected_deterministic=deterministic_report,
        selected_semantic=semantic_report,
        selected_technical=technical_report,
    ):

        return hybrid_quality_validator.combine_reports(
            questions=selected_questions,
            configuration=request.configuration,
            deterministic_report=selected_deterministic,
            semantic_report=selected_semantic,
            technical_report=selected_technical,
        )

    result = combine()

    output = Path("hybrid_quality_report.json")

    output.write_text(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # ==================================================
    # DISPLAY SUMMARY
    # ==================================================

    print("\n" + "=" * 65)
    print("HYBRID QUALITY ASSESSMENT SUMMARY")
    print("=" * 65)

    fields = [
        "success",
        "status",
        "total_questions",
        "passed_questions",
        "flagged_questions",
        "correction_required_count",
        "critical_review_count",
        "conflict_count",
        "overall_quality_score",
        "review_required",
        "flagged_indices",
        "regeneration_indices",
        "protected_review_indices",
        "incomplete_indices",
        "layer_completion",
        "processing_time_ms",
    ]

    for field in fields:

        print(f"{field}: {result[field]}")

    print("\nStage timings:", result["stage_timings"])

    for item in result["question_results"]:

        print("\n" + "=" * 65)

        print("Question:", item["question_index"] + 1)
        print("Original:", item["question"])
        print("Status:", item["status"])
        print("Quality score:", item["quality_score"])
        print("Reported LLM score:", item["reported_llm_score"])
        print("Semantic similarity:", item["semantic_similarity"])
        print("Technical verdict:", item["technical_verdict"])
        print("Recommended action:", item["recommended_action"])
        print("Protected:", item["protected"])
        print("Regeneration candidate:", item["regeneration_candidate"])

        print("\nLAYER STATUSES")

        for layer, status in item["layer_statuses"].items():

            print(f"  {layer}: {status}")

        print("\nDETECTED CONFLICTS")

        for conflict in item["conflicts"]:

            print("Code:", conflict["code"])
            print("Description:", conflict["description"])
            print("Resolution:", conflict["resolution"])

        print("\nDETECTED ISSUES")

        for issue in item["issues"]:

            print(
                f"\n[{issue['severity'].upper()}] "
                f"{issue['source']}"
            )

            print("Code:", issue["code"])
            print("Dimension:", issue["dimension"])
            print("Description:", issue["description"])
            print("Recommendation:", issue["recommendation"])

    # ==================================================
    # AUTOMATED ASSERTIONS
    # ==================================================

    print("\n" + "=" * 65)
    print("AUTOMATED VALIDATION TESTS")
    print("=" * 65)

    passed_tests = []

    def check(name, condition):

        assert condition, f"FAILED: {name}"

        passed_tests.append(name)

        print(f"[PASS] {name}")

    check(
        "All validation layers completed",
        result["success"]
        and all(result["layer_completion"].values()),
    )

    check(
        "Question count preserved",
        result["total_questions"] == len(questions),
    )

    check(
        "Overall quality score calculated",
        result["overall_quality_score"] is not None,
    )

    check(
        "Question 1 requires review",
        result["question_results"][0]["status"]
        == "review_required",
    )

    check(
        "Question 2 requires correction",
        result["question_results"][1]["status"]
        == "correction_required",
    )

    check(
        "Semantic warning alone does not trigger regeneration",
        0 not in result["regeneration_indices"],
    )

    check(
        "Question 2 eligible for regeneration",
        1 in result["regeneration_indices"],
    )

    check(
        "Conflicting assessments detected",
        result["conflict_count"] > 0,
    )

    check(
        "Unexplained fairness score detected",
        any(
            issue["code"] == "UNEXPLAINED_LOW_SCORE"
            and issue["dimension"] == "fairness"
            for issue in result["question_results"][1]["issues"]
        ),
    )

    # ==================================================
    # PROTECTED QUESTION TEST
    # ==================================================

    protected_questions = list(questions)

    protected_questions[1] = (
        questions[1].model_copy(
            update={"mandatory": True}
        )
    )

    protected_result = combine(
        selected_questions=protected_questions
    )

    check(
        "Mandatory question protected from regeneration",
        1 not in protected_result["regeneration_indices"],
    )

    check(
        "Mandatory question requires recruiter review",
        1 in protected_result["protected_review_indices"],
    )

    # ==================================================
    # DEGRADED VALIDATION TEST
    # ==================================================

    unavailable_technical_report = {
        "success": False,
        "status": "degraded",
        "question_results": [],
        "warnings": [
            "Simulated technical validator failure"
        ],
    }

    degraded_result = combine(
        selected_technical=unavailable_technical_report
    )

    check(
        "Unavailable technical layer detected",
        not degraded_result["success"]
        and degraded_result["status"] == "degraded",
    )

    check(
        "Incomplete validation requires review",
        degraded_result["review_required"]
        and len(degraded_result["incomplete_indices"])
        == len(questions),
    )

    check(
        "No regeneration during incomplete validation",
        not degraded_result["regeneration_indices"],
    )

    # ==================================================
    # CRITICAL ISSUE OVERRIDE TEST
    # ==================================================

    critical_report = deepcopy(
        deterministic_report
    )

    critical_report["question_results"][0]["issues"].append({
        "code": "SIMULATED_CRITICAL_ISSUE",
        "dimension": "fairness",
        "severity": "critical",
        "message": "Simulated critical validation issue.",
        "recommendation": "Manual review required.",
    })

    critical_result = combine(
        selected_deterministic=critical_report
    )

    check(
        "Critical issue overrides high quality score",
        critical_result["question_results"][0]["status"]
        == "critical_review_required",
    )

    check(
        "Critical issue requires manual review",
        critical_result["question_results"][0]["recommended_action"]
        == "manual_critical_review",
    )

    check(
        "Critical question excluded from automatic regeneration",
        0 not in critical_result["regeneration_indices"],
    )

    # ==================================================
    # SCORE RECALCULATION TEST
    # ==================================================

    weights = hybrid_quality_validator.QUALITY_WEIGHTS

    for item in result["question_results"]:

        scores = item["dimension_scores"]

        expected_score = round(
            sum(
                weights[key] * value
                for key, value in scores.items()
                if value is not None
            )
            / sum(
                weights[key]
                for key, value in scores.items()
                if value is not None
            ),
            2,
        )

        check(
            f"Question {item['question_index'] + 1} "
            "weighted score verified",
            item["quality_score"] == expected_score,
        )

    # ==================================================
    # ORIGINAL QUESTION INTEGRITY
    # ==================================================

    check(
        "Original questions remain unchanged",
        original_questions == [
            question.model_dump(mode="json")
            for question in questions
        ],
    )

    print("\n" + "=" * 65)
    print("ALL HYBRID QUALITY VALIDATION TESTS PASSED")
    print("Total passed tests:", len(passed_tests))
    print("Additional LLM API requests: 0")
    print("Report saved:", output)
    print("=" * 65)


if __name__ == "__main__":
    main()
