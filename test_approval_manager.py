from pathlib import Path
import json
from unittest.mock import patch

from app.schemas.interview import (
    InterviewQuestion,
    QuestionGenerationRequest,
)

from app.interview_intelligence.approval_manager import (
    approval_manager,
)

from app.core.embedding_service import embedding_service


print("=" * 60)
print("INTERVIEW APPROVAL MANAGER TEST")
print("=" * 60)


# Reconstruct the previous pipeline test configuration

request = QuestionGenerationRequest.model_validate({
    "candidate_context": {
        "resume_summary": (
            "AI/ML developer with two years of experience "
            "in Python, machine learning, SQL and data analysis."
        ),
        "jd_summary": (
            "Looking for an AI/ML developer with strong Python, "
            "machine learning, FastAPI and SQL skills."
        ),
        "job_title": "AI/ML Developer",
        "candidate_skills": [
            "Python", "Machine Learning", "SQL", "Pandas"
        ],
        "required_skills": [
            "Python", "Machine Learning", "FastAPI", "SQL"
        ],
        "matched_skills": [
            "Python", "Machine Learning", "SQL"
        ],
        "missing_skills": ["FastAPI"],
        "experience_years": 2.0,
        "ats_score": 85.0,
        "relevance_score": 78.0,
    },

    "configuration": {
        "total_questions": 8,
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

                "focus_skills": [
                    "Python",
                    "Exception Handling",
                ],

                "mandatory_questions": [
                    {
                        "question": "Explain Python decorators.",
                        "difficulty": "medium",
                        "category": "technical",
                    }
                ],
            },

            {
                "domain_name": "Machine Learning",
                "total_questions": 4,
                "difficulty_mode": "automatic",

                "focus_skills": [
                    "Supervised Learning",
                    "Model Evaluation",
                    "Data Preprocessing",
                ],

                "mandatory_questions": [
                    {
                        "question": (
                            "What is overfitting in machine learning?"
                        ),
                        "difficulty": "easy",
                        "category": "technical",
                    }
                ],
            },
        ],

        "personalised_questions": [
            {
                "question": (
                    "Describe your most challenging "
                    "machine learning project."
                ),
                "difficulty": "medium",
                "required": True,
                "include_in_interview": True,
            }
        ],

        "preferences": {
            "language": "en",
            "focus_skills": [
                "Python",
                "Machine Learning",
            ],
            "excluded_topics": [
                "Blockchain",
                "Cryptocurrency",
            ],
            "custom_instructions": (
                "Generate practical, job-relevant questions. "
                "Avoid unnecessary theoretical complexity."
            ),
            "include_reference_answers": True,
            "include_follow_up_questions": False,
        },
    },
})


# Load previously generated questions

with open(
    str(Path(__file__).resolve().parent / "tests" / "fixtures" / "approval_interview_baseline.json"),
    "r",
    encoding="utf-8",
) as file:

    pipeline_result = json.load(file)


questions = [
    InterviewQuestion.model_validate(question)
    for question in pipeline_result["questions"]
]

original_questions = [
    question.model_dump()
    for question in questions
]

recruiter_id = "test-recruiter-001"


# Helper for testing rejected operations

def expect_rejection(operation):

    try:

        operation()

    except ValueError as exc:

        print("Correctly rejected:", str(exc))

    else:

        raise AssertionError(
            "Invalid operation was accepted"
        )


# Test 1: Approval readiness

print("\n1. APPROVAL READINESS")

readiness = approval_manager.check_approval_readiness(
    request=request,
    questions=questions,
)

print(json.dumps(readiness, indent=4))

assert readiness["ready_for_approval"] is True, (
    readiness["errors"]
)

assert len(readiness["question_hash"]) == 64

assert len(readiness["configuration_hash"]) == 64

assert (
    readiness["reference_answer_coverage"]
    ["coverage_percentage"] == 100.0
)

print("Approval readiness: PASSED")


# Test 2: Submit interview for approval

print("\n2. SUBMIT FOR APPROVAL")

submission = approval_manager.submit_for_approval(
    request=request,
    questions=questions,
    current_status="draft",
)

assert submission["success"] is True

assert (
    submission["approval_status"]
    == "pending_approval"
)

print("Submission: PASSED")


# Test 3: Approve interview

print("\n3. INTERVIEW APPROVAL")

approval = approval_manager.approve_interview(
    request=request,
    questions=questions,
    current_status="pending_approval",
    recruiter_id=recruiter_id,
    expected_question_hash=readiness["question_hash"],
    expected_configuration_hash=(
        readiness["configuration_hash"]
    ),
    acknowledge_warnings=True,
)

print(json.dumps(approval, indent=4))

assert approval["success"] is True

assert approval["approval_status"] == "approved"

assert approval["approved_by"] == recruiter_id

assert approval["approved_question_hash"] == (
    readiness["question_hash"]
)

print("Interview approval: PASSED")


# Test 4: Status permissions

print("\n4. STATUS PERMISSIONS")

for status in [
    "draft",
    "pending_approval",
    "approved",
    "locked",
]:

    permissions = approval_manager.get_permissions(
        status
    )

    print(status, ":", permissions)

    assert permissions["can_edit"] == (
        status in ["draft", "pending_approval"]
    )

    assert permissions["can_start"] == (
        status == "approved"
    )

    assert permissions["is_locked"] == (
        status == "locked"
    )

print("Status permissions: PASSED")


# Test 5: Question tamper detection

print("\n5. QUESTION TAMPER DETECTION")

modified_questions = [
    question.model_copy(deep=True)
    for question in questions
]

modified_questions[0].question = (
    "This question was modified after approval."
)

assert not approval_manager.verify_question_integrity(
    modified_questions,
    approval["approved_question_hash"],
)

expect_rejection(
    lambda: approval_manager.lock_interview(
        request=request,
        questions=modified_questions,
        current_status="approved",
        approved_question_hash=(
            approval["approved_question_hash"]
        ),
        approved_configuration_hash=(
            approval["approved_configuration_hash"]
        ),
    )
)

print("Question tamper detection: PASSED")


# Test 6: Configuration tamper detection

print("\n6. CONFIGURATION TAMPER DETECTION")

modified_request = request.model_copy(deep=True)

modified_request.configuration.preferences.language = "hi"

assert (
    approval_manager.generate_configuration_hash(
        modified_request
    )
    != approval["approved_configuration_hash"]
)

expect_rejection(
    lambda: approval_manager.lock_interview(
        request=modified_request,
        questions=questions,
        current_status="approved",
        approved_question_hash=(
            approval["approved_question_hash"]
        ),
        approved_configuration_hash=(
            approval["approved_configuration_hash"]
        ),
    )
)

print("Configuration tamper detection: PASSED")


# Test 7: Question order integrity

print("\n7. QUESTION ORDER INTEGRITY")

reordered_questions = list(reversed(questions))

assert not approval_manager.verify_question_integrity(
    reordered_questions,
    approval["approved_question_hash"],
)

print("Question order integrity: PASSED")


# Test 8: Reference answer integrity

print("\n8. REFERENCE ANSWER INTEGRITY")

modified_answers = [
    question.model_copy(deep=True)
    for question in questions
]

modified_answers[0].reference_answer = (
    "Modified reference answer."
)

assert not approval_manager.verify_question_integrity(
    modified_answers,
    approval["approved_question_hash"],
)

print("Reference answer integrity: PASSED")


# Test 9: Reopen approved interview

print("\n9. REOPEN INTERVIEW")

reopened = approval_manager.reopen_interview(
    current_status="approved",
    recruiter_id=recruiter_id,
    reason="Recruiter wants to review the question set.",
)

assert reopened["success"] is True

assert reopened["approval_status"] == "pending_approval"

assert reopened["requires_new_approval"] is True

assert reopened["approved_question_hash"] is None

assert reopened["approved_configuration_hash"] is None

print("Interview reopening: PASSED")


# Test 10: Reapprove interview

print("\n10. REAPPROVE INTERVIEW")

reapproval = approval_manager.approve_interview(
    request=request,
    questions=questions,
    current_status=reopened["approval_status"],
    recruiter_id=recruiter_id,
    expected_question_hash=readiness["question_hash"],
    expected_configuration_hash=(
        readiness["configuration_hash"]
    ),
    acknowledge_warnings=True,
)

assert reapproval["success"] is True

assert reapproval["approval_status"] == "approved"

print("Interview reapproval: PASSED")


# Test 11: Lock approved interview

print("\n11. LOCK INTERVIEW")

locked = approval_manager.lock_interview(
    request=request,
    questions=questions,
    current_status=reapproval["approval_status"],
    approved_question_hash=(
        reapproval["approved_question_hash"]
    ),
    approved_configuration_hash=(
        reapproval["approved_configuration_hash"]
    ),
)

print(json.dumps(locked, indent=4))

assert locked["success"] is True

assert locked["approval_status"] == "locked"

assert locked["modification_allowed"] is False

assert locked["total_questions"] == 8

print("Interview locking: PASSED")


# Test 12: Candidate-safe question response

print("\n12. CANDIDATE DATA PROTECTION")

candidate_allowed_fields = {
    "question_number",
    "total_questions",
    "question",
    "estimated_time_minutes",
}

for index in range(len(questions)):

    candidate_question = (
        approval_manager.get_candidate_question(
            questions=questions,
            question_index=index,
            current_status="locked",
            approved_question_hash=locked["question_hash"],
        )
    )

    assert set(candidate_question.keys()) == (
        candidate_allowed_fields
    )

    assert candidate_question["question_number"] == (
        index + 1
    )

    assert candidate_question["question"] == (
        questions[index].question
    )

print(json.dumps(candidate_question, indent=4))

print("Candidate data protection: PASSED")


# Test 13: Invalid lifecycle transitions

print("\n13. INVALID LIFECYCLE TRANSITIONS")

invalid_transitions = [
    ("draft", "approved"),
    ("draft", "locked"),
    ("pending_approval", "locked"),
    ("locked", "approved"),
    ("locked", "draft"),
    ("locked", "pending_approval"),
]

for current_status, new_status in invalid_transitions:

    expect_rejection(
        lambda: approval_manager.validate_transition(
            current_status,
            new_status,
        )
    )

expect_rejection(
    lambda: approval_manager.reopen_interview(
        current_status="locked",
        recruiter_id=recruiter_id,
        reason="Invalid reopening attempt",
    )
)

print("Invalid transitions: PASSED")


# Test 14: Candidate access before locking

print("\n14. PREMATURE CANDIDATE ACCESS")

for status in [
    "draft",
    "pending_approval",
    "approved",
]:

    expect_rejection(
        lambda: approval_manager.get_candidate_question(
            questions=questions,
            question_index=0,
            current_status=status,
            approved_question_hash=locked["question_hash"],
        )
    )

print("Premature candidate access: PASSED")


# Test 15: Missing reference answers

print("\n15. MISSING REFERENCE ANSWERS")

incomplete_questions = [
    question.model_copy(deep=True)
    for question in questions
]

incomplete_questions[0].reference_answer = None

incomplete_readiness = (
    approval_manager.check_approval_readiness(
        request=request,
        questions=incomplete_questions,
    )
)

assert incomplete_readiness["ready_for_approval"] is False

assert (
    "Required reference answers are missing"
    in incomplete_readiness["errors"]
)

print("Missing reference answers rejected: PASSED")


# Test 16: Missing question validation

print("\n16. MISSING QUESTION VALIDATION")

invalid_readiness = (
    approval_manager.check_approval_readiness(
        request=request,
        questions=questions[:-1],
    )
)

assert invalid_readiness["ready_for_approval"] is False

assert len(invalid_readiness["errors"]) > 0

print("Missing question validation: PASSED")


# Test 17: Warning acknowledgement

print("\n17. WARNING ACKNOWLEDGEMENT")

with patch.object(
    embedding_service,
    "calculate_similarity_matrix",
    side_effect=RuntimeError(
        "Simulated embedding failure"
    ),
):

    degraded_readiness = (
        approval_manager.check_approval_readiness(
            request=request,
            questions=questions,
        )
    )

    assert degraded_readiness["requires_review"] is True

    warning_approval = (
        approval_manager.approve_interview(
            request=request,
            questions=questions,
            current_status="pending_approval",
            recruiter_id=recruiter_id,
            expected_question_hash=(
                readiness["question_hash"]
            ),
            expected_configuration_hash=(
                readiness["configuration_hash"]
            ),
            acknowledge_warnings=False,
        )
    )

    assert warning_approval["success"] is False

    assert (
        warning_approval["approval_status"]
        == "pending_approval"
    )

print("Warning acknowledgement: PASSED")


# Test 18: Original question preservation

print("\n18. ORIGINAL QUESTION PRESERVATION")

assert [
    question.model_dump()
    for question in questions
] == original_questions

print("Original question preservation: PASSED")


# Save synthetic backend integration sample

with open(
    "approval_manager_output.json",
    "w",
    encoding="utf-8",
) as file:

    json.dump(
        {
            "readiness": readiness,
            "approval": reapproval,
            "locking": locked,
            "candidate_response": (
                approval_manager.get_candidate_question(
                    questions=questions,
                    question_index=0,
                    current_status="locked",
                    approved_question_hash=(
                        locked["question_hash"]
                    ),
                )
            ),
        },
        file,
        indent=4,
        ensure_ascii=False,
    )


# Final summary

print("\n" + "=" * 60)
print("APPROVAL MANAGER TEST SUMMARY")
print("=" * 60)

print("Total tests: 18")
print("Total questions:", len(questions))
print("Approval readiness: PASSED")
print("Recruiter approval: PASSED")
print("Question integrity: PASSED")
print("Configuration integrity: PASSED")
print("Reference answer integrity: PASSED")
print("Question order integrity: PASSED")
print("Interview reopening: PASSED")
print("Interview locking: PASSED")
print("Candidate data protection: PASSED")
print("Invalid transitions: PASSED")
print("Warning acknowledgement: PASSED")
print("Final approval status:", locked["approval_status"])
print("Gemini/Groq API requests: 0")
print("Backend sample: approval_manager_output.json")

print("\nAll Approval Manager assertions passed")