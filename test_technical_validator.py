
import json
from pathlib import Path

from test_ai_api import request_data

from app.schemas.interview import (
    InterviewQuestion,
    QuestionGenerationRequest,
)

from app.interview_intelligence.technical_validator import (
    technical_validator,
)


def main():

    print("=" * 60)
    print("HIREIQ - TECHNICAL QUALITY ASSESSMENT")
    print("=" * 60)

    request = QuestionGenerationRequest.model_validate(
        request_data
    )

    source = (Path(__file__).resolve().parent / "tests" / "fixtures" / "interview_generation_baseline.json")

    if not source.exists():
        raise FileNotFoundError(
            "live_ai_api_output.json not found"
        )

    data = json.loads(
        source.read_text(encoding="utf-8")
    )

    questions = [
        InterviewQuestion.model_validate(question)
        for question in data["questions"]
    ]

    print(f"\nQuestions to assess: {len(questions)}")
    print("Preferred reviewer: Gemini")
    print("Fallback reviewer: Groq")
    print("\nStarting live quality assessment...\n")

    result = technical_validator.validate_questions(
        questions=questions,
        candidate_context=request.candidate_context,
        configuration=request.configuration,
    )

    output = Path("technical_quality_report.json")

    output.write_text(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\nASSESSMENT SUMMARY")
    print("-" * 60)

    print("Success:", result["success"])
    print("Status:", result["status"])
    print("Total questions:", result["total_questions"])
    print("Assessed:", result["assessed_questions"])
    print("Unassessed:", result["unassessed_questions"])
    print("Passed:", result["passed_questions"])
    print("Flagged:", result["flagged_questions"])
    print("Overall score:", result["overall_quality_score"])
    print("Providers:", result["providers_used"])
    print("Models:", result["models_used"])
    print("Tokens:", result["reported_total_tokens"])
    print("Batches:", result["attempted_batches"])

    print(
        "Processing time:",
        round(result["processing_time_ms"] / 1000, 2),
        "seconds",
    )

    for item in result["question_results"]:

        print("\n" + "=" * 60)

        print("Question:", item["question_index"] + 1)
        print("Original:", item["question"])
        print("Status:", item["status"])
        print("Quality score:", item["quality_score"])
        print("Technical verdict:", item["technical_verdict"])
        print("Confidence:", item["confidence"])

        print("\nDIMENSION SCORES")

        for dimension, score in item["scores"].items():
            print(f"  {dimension}: {score}")

        print("\nDETECTED ISSUES")

        if not item["issues"]:
            print("No issues reported.")

        for issue in item["issues"]:

            print(
                f"\n[{issue['severity'].upper()}] "
                f"{issue['dimension']}"
            )

            print("Issue:", issue["description"])
            print("Recommendation:", issue["recommendation"])

        print(
            "\nSuggested question:",
            item["suggested_question"],
        )

        print(
            "\nSuggested reference answer:",
            item["suggested_reference_answer"],
        )

        print("\nSummary:", item["summary"])

    print("\nWarnings:", result["warnings"])
    print("\nReport saved:", output)

    assert result["success"], (
        "Technical assessment did not complete."
    )

    assert result["assessed_questions"] == len(questions)

    assert result["overall_quality_score"] is not None

    assert not result["failed_indices"]

    print("\n" + "=" * 60)
    print("TECHNICAL QUALITY ASSESSMENT TEST PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()
