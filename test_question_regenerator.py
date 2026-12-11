import json
from unittest.mock import patch

from app.schemas.interview import (
    QuestionGenerationRequest,
    InterviewQuestion,
)

from app.interview_intelligence.question_regenerator import (
    question_regenerator,
)

from app.core.model_router import model_router
from app.providers.base import ProviderResponse


print("=" * 60)
print("QUESTION REGENERATOR TEST")
print("=" * 60)


# Prepare interview configuration

request = QuestionGenerationRequest.model_validate({
    "candidate_context": {
        "resume_summary": (
            "Python developer with two years of experience "
            "in backend development and machine learning."
        ),
        "jd_summary": (
            "Python developer required with knowledge "
            "of Python, SQL and REST APIs."
        ),
        "job_title": "Python Developer",
        "candidate_skills": [
            "Python", "SQL", "Machine Learning"
        ],
        "required_skills": [
            "Python", "SQL", "REST APIs"
        ],
        "matched_skills": ["Python", "SQL"],
        "missing_skills": ["REST APIs"],
        "experience_years": 2.0,
        "ats_score": 85.0,
        "relevance_score": 78.0,
    },
    "configuration": {
        "total_questions": 4,
        "generation_mode": "hybrid",
        "domains": [
            {
                "domain_name": "Python",
                "total_questions": 3,
                "difficulty_mode": "manual",
                "difficulty_distribution": {
                    "easy": 1,
                    "medium": 1,
                    "hard": 1,
                },
                "focus_skills": ["Python"],
                "mandatory_questions": [
                    {
                        "question": "Explain Python decorators.",
                        "difficulty": "medium",
                        "category": "technical",
                    }
                ],
            }
        ],
        "personalised_questions": [
            {
                "question": (
                    "Describe your most challenging project."
                ),
                "difficulty": "medium",
                "required": True,
                "include_in_interview": True,
            }
        ],
        "preferences": {
            "language": "en",
            "include_reference_answers": True,
            "include_follow_up_questions": False,
        },
    },
})


# Existing interview questions

questions = [
    InterviewQuestion(
        question="Explain Python decorators.",
        domain="Python",
        difficulty="medium",
        category="technical",
        source="recruiter_domain",
        mandatory=True,
    ),

    InterviewQuestion(
        question="What is the difference between a list and a tuple?",
        domain="Python",
        difficulty="easy",
        category="technical",
        source="ai",
        reference_answer=(
            "Lists are mutable while tuples are immutable."
        ),
    ),

    InterviewQuestion(
        question="How would you optimize a large Python data pipeline?",
        domain="Python",
        difficulty="hard",
        category="technical",
        source="ai",
        reference_answer=(
            "Use profiling, batching and memory-efficient processing."
        ),
    ),

    InterviewQuestion(
        question="Describe your most challenging project.",
        difficulty="medium",
        category="personalised",
        source="recruiter_personalised",
        mandatory=True,
    ),
]


original_questions = [
    question.model_dump()
    for question in questions
]


# Test 1: Live AI question regeneration

print("\n1. LIVE QUESTION REGENERATION")

result = question_regenerator.regenerate_question(
    request=request,
    questions=questions,
    question_index=1,
    custom_instructions=(
        "Generate a fundamental question about "
        "Python exception handling."
    ),
    approval_status="pending_approval",
)

print(json.dumps(result, indent=4))

assert result["success"] is True, result["warnings"]

assert result["total_questions"] == 4

assert result["question_index"] == 1

assert result["approval_status"] == "pending_approval"

replacement = result["replacement_question"]

assert replacement is not None

assert replacement["question"] != questions[1].question

assert replacement["difficulty"] == "easy"

assert replacement["domain"] == "Python"

assert replacement["category"] == "technical"

assert replacement["source"] == "ai"

assert replacement["mandatory"] is False

assert replacement["reference_answer"]

assert replacement["follow_up_questions"] == []

print("Live question regeneration: PASSED")


# Test 2: Unselected questions remain unchanged

print("\n2. QUESTION PRESERVATION")

for index in [0, 2, 3]:

    assert (
        result["questions"][index]
        == original_questions[index]
    )

print("Unselected questions preserved: PASSED")


# Test 3: Recruiter question protection

print("\n3. RECRUITER QUESTION PROTECTION")

for index in [0, 3]:

    try:

        question_regenerator.regenerate_question(
            request=request,
            questions=questions,
            question_index=index,
        )

    except ValueError as exc:

        print("Protected question rejected:", str(exc))

    else:

        raise AssertionError(
            "Protected question was accepted"
        )

print("Recruiter question protection: PASSED")


# Test 4: Approval and locking restrictions

print("\n4. APPROVAL RESTRICTIONS")

for status in ["approved", "locked"]:

    try:

        question_regenerator.regenerate_question(
            request=request,
            questions=questions,
            question_index=1,
            approval_status=status,
        )

    except ValueError as exc:

        print(status, ":", str(exc))

    else:

        raise AssertionError(
            "Restricted interview modification accepted"
        )

print("Approval restrictions: PASSED")


# Test 5: Invalid question index

print("\n5. INVALID INDEX HANDLING")

for index in [-1, 4, 100, True]:

    try:

        question_regenerator.regenerate_question(
            request=request,
            questions=questions,
            question_index=index,
        )

    except ValueError:

        print("Invalid index rejected:", index)

    else:

        raise AssertionError(
            "Invalid question index accepted"
        )

print("Invalid index handling: PASSED")


# Test 6: Simulated provider failure

print("\n6. PROVIDER FAILURE HANDLING")

failed_response = ProviderResponse(
    success=False,
    provider="groq",
    model="test-model",
    error="Simulated provider failure",
    status_code=503,
)

with patch.object(
    model_router,
    "generate",
    return_value=failed_response,
) as mocked_generate:

    failed_result = (
        question_regenerator.regenerate_question(
            request=request,
            questions=questions,
            question_index=1,
            approval_status="pending_approval",
        )
    )

    assert failed_result["success"] is False

    assert failed_result["replacement_question"] is None

    assert failed_result["questions"] == original_questions

    assert failed_result["total_questions"] == 4

    assert len(failed_result["warnings"]) > 0

    assert mocked_generate.call_count == 1

print("Provider failure handling: PASSED")


# Test 7: Original question mutation check

print("\n7. ORIGINAL QUESTION MUTATION CHECK")

assert [
    question.model_dump()
    for question in questions
] == original_questions

print("Original questions unchanged: PASSED")


# Final summary

print("\n" + "=" * 60)
print("QUESTION REGENERATION TEST SUMMARY")
print("=" * 60)

print("Success:", result["success"])

print(
    "Original question:",
    result["original_question"]["question"],
)

print(
    "Replacement question:",
    replacement["question"],
)

print("Difficulty:", replacement["difficulty"])
print("Domain:", replacement["domain"])
print("Providers:", result["providers_used"])
print("Tokens:", result["total_tokens"])
print("Attempts:", result["attempts"])

print(
    "Semantic review required:",
    result["semantic_review_required"],
)

print(
    "Processing time:",
    result["processing_time_ms"],
    "ms",
)

print("Warnings:", result["warnings"])

print("\nAll Question Regenerator assertions passed")