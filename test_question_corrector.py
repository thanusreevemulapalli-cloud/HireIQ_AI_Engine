
"""
HireIQ AI Engine
Intelligent Question Corrector - Regression Test Suite

38 reconstructed original test scenarios.
12 additional safety regression scenarios.

All external correction calls are mocked.
No live AI API requests are required.
"""

import copy
import json

from pathlib import Path
from unittest.mock import patch

import pytest

from app.schemas.interview import (
    InterviewQuestion,
    QuestionGenerationRequest,
)

from app.interview_intelligence.question_corrector import (
    question_corrector as c,
)

from test_ai_api import request_data


ROOT = Path(__file__).resolve().parent


# ==========================================================
# TEST DATA
# ==========================================================

@pytest.fixture
def data():

    request = QuestionGenerationRequest.model_validate(
        request_data
    )

    output = json.loads(
        (ROOT / "tests" / "fixtures" / "interview_generation_baseline.json").read_text(
            encoding="utf-8-sig"
        )
    )

    questions = [
        InterviewQuestion.model_validate(question)
        for question in output["questions"]
    ]

    report = json.loads(
        (ROOT / "tests" / "fixtures" / "hybrid_quality_baseline.json").read_text(
            encoding="utf-8-sig"
        )
    )

    assessment = report["question_results"][1]

    assert assessment["question"] == questions[1].question

    assert assessment["regeneration_candidate"]

    corrected = questions[1].model_copy(
        update={
            "question": (
                "A Random Forest classifier achieves high "
                "training accuracy but low test accuracy. "
                "Explain two possible causes and one "
                "solution for each."
            ),
            "reference_answer": (
                "Overfitting: limit tree depth and tune "
                "using cross-validation. Distribution shift: "
                "investigate distributions and collect "
                "representative data."
            ),
            "expected_keywords": [
                "overfitting",
                "distribution shift",
            ],
            "evaluation_criteria": [
                "Identifies two causes and appropriate solutions."
            ],
        }
    )

    return (
        request,
        questions,
        report,
        assessment,
        corrected,
    )


# ==========================================================
# MOCK QUALITY REVALIDATION
# ==========================================================

def review(question, **updates):

    report = {
        "success": True,
        "validation_completed": True,
        "overall_quality_score": 92.0,
        "providers_used": ["gemini"],
        "reported_total_tokens": 500,
        "critical_review_count": 0,
        "warnings": [],
        "question_results": [
            {
                "question_index": 0,
                "question": question.question,
                "status": "quality_screening_passed",
                "quality_score": 92.0,
                "technical_verdict": "appears_correct",
                "confidence": "high",
                "missing_validation_layers": [],
                "issues": [],
            }
        ],
    }

    report.update(updates)

    return report


# ==========================================================
# 1. CORRECTION ELIGIBILITY TESTS
# ==========================================================

@pytest.mark.parametrize(
    "case",
    [
        "eligible",
        "semantic",
        "mandatory",
        "critical",
        "incomplete",
        "mismatch",
    ],
)
def test_eligibility(data, case):

    _, questions, _, assessment, _ = data

    question = questions[1]

    assessment = copy.deepcopy(assessment)

    if case == "semantic":

        assessment.update(
            status="review_required",
            regeneration_candidate=False,
        )

    if case == "mandatory":

        question = question.model_copy(
            update={"mandatory": True}
        )

    if case == "critical":

        assessment["status"] = "critical_review_required"

    if case == "incomplete":

        assessment["missing_validation_layers"] = [
            "technical"
        ]

    if case == "mismatch":

        assessment["question"] = "Different question"

    eligible, reason = c._check_eligibility(
        question,
        assessment,
    )

    assert eligible == (case == "eligible"), reason


# ==========================================================
# 2. CONSTRAINT PRESERVATION TESTS
# ==========================================================

@pytest.mark.parametrize(
    "case",
    [
        "valid",
        "domain",
        "duration",
        "mandatory",
        "missing_answer",
        "unchanged",
        "reference_only",
    ],
)
def test_constraints(data, case):

    request, questions, _, _, corrected = data

    original = questions[1]

    strategy = "question_and_answer_correction"

    changes = {
        "domain": {
            "domain": "Other"
        },
        "duration": {
            "estimated_time_minutes": 5
        },
        "mandatory": {
            "mandatory": True
        },
        "missing_answer": {
            "reference_answer": None
        },
    }

    if case in changes:

        corrected = corrected.model_copy(
            update=changes[case]
        )

    if case == "unchanged":

        corrected = original

    if case == "reference_only":

        strategy = "reference_answer_correction"

    errors = c._validate_constraints(
        original,
        corrected,
        request,
        strategy,
    )

    assert bool(errors) == (case != "valid"), errors


# ==========================================================
# 3. CORRECTION ACCEPTANCE AND SAFETY TESTS
# ==========================================================

@pytest.mark.parametrize(
    "case",
    [
        "improved",
        "low",
        "incorrect",
        "unavailable",
        "actionable",
        "groq",
        "invalid_original",
        "nan",
        "out_of_range",
        "identity",
        "index",
        "incomplete",
        "missing_layer",
        "low_confidence",
        "no_reference",
        "required_reference",
    ],
)
def test_acceptance(data, case):

    _, _, _, assessment, corrected = data

    assessment = copy.deepcopy(assessment)

    report = review(corrected)

    item = report["question_results"][0]

    if case == "low":

        item["quality_score"] = 75

    if case == "incorrect":

        item["technical_verdict"] = "incorrect"

    if case == "unavailable":

        report["success"] = False

    if case == "actionable":

        item["issues"] = [
            {
                "advisory_only": False
            }
        ]

    if case == "groq":

        report["providers_used"] = ["groq"]

    if case == "invalid_original":

        assessment["quality_score"] = None

    if case == "nan":

        item["quality_score"] = float("nan")

    if case == "out_of_range":

        item["quality_score"] = 101

    if case == "identity":

        item["question"] = "Wrong question"

    if case == "index":

        item["question_index"] = 1

    if case == "incomplete":

        report["validation_completed"] = False

    if case == "missing_layer":

        item["missing_validation_layers"] = [
            "technical"
        ]

    if case == "low_confidence":

        item["confidence"] = "low"

    if case in (
        "no_reference",
        "required_reference",
    ):

        item["technical_verdict"] = "not_assessed"

    accepted, errors = c._evaluate_correction(
        original_assessment=assessment,
        revalidation_report=report,
        require_reference_answer=(
            case != "no_reference"
        ),
        corrected_question=corrected,
    )

    expected = case in (
        "improved",
        "no_reference",
    )

    assert accepted == expected, errors


# ==========================================================
# MOCKED CORRECTION WORKFLOW
# ==========================================================

@pytest.fixture
def workflow(data):

    request, questions, report, assessment, corrected = data

    with patch.object(
        c,
        "_generate_correction",
        return_value=(
            corrected,
            "gemini",
            "mock-model",
            700,
        ),
    ) as generation_mock, patch(
        "app.interview_intelligence.question_corrector."
        "quality_validator.validate_question",
        return_value={
            "critical_issue_count": 0,
            "high_issue_count": 0,
            "issues": [],
        },
    ), patch(
        "app.interview_intelligence.question_corrector."
        "duplicate_detector.analyze_questions",
        return_value={
            "success": True,
            "semantic_analysis_available": True,
            "matches": [],
        },
    ) as duplicate_mock, patch.object(
        c,
        "_revalidate_question",
        return_value=review(corrected),
    ) as revalidation_mock:

        yield (
            request,
            questions,
            report,
            assessment,
            corrected,
            generation_mock,
            duplicate_mock,
            revalidation_mock,
        )


# ==========================================================
# 4. SELECTIVE CORRECTION WORKFLOW TESTS
# ==========================================================

@pytest.mark.parametrize(
    "case",
    [
        "success",
        "eligible_only",
        "one_request",
        "count",
        "unselected",
        "replacement",
        "review",
        "final_validation",
        "input_integrity",
    ],
)
def test_selective(workflow, case):

    (
        request,
        questions,
        report,
        assessment,
        corrected,
        generation_mock,
        duplicate_mock,
        revalidation_mock,
    ) = workflow

    before = [
        question.model_dump(mode="json")
        for question in questions
    ]

    result = c.correct_interview(
        request=request,
        questions=questions,
        hybrid_report=report,
        max_corrections=1,
    )

    checks = {
        "success": result["success"],

        "eligible_only": (
            result["corrected_indices"] == [1]
        ),

        "one_request": (
            generation_mock.call_count == 1
        ),

        "count": (
            result["total_questions"] == len(questions)
        ),

        "unselected": (
            result["questions"][0] == before[0]
        ),

        "replacement": (
            result["questions"][1]
            == corrected.model_dump(mode="json")
        ),

        "review": (
            result["review_required"]
        ),

        "final_validation": (
            result["final_validation_required"]
        ),

        "input_integrity": (
            [
                question.model_dump(mode="json")
                for question in questions
            ] == before
        ),
    }

    assert checks[case], result


# ==========================================================
# 5. DUPLICATE HANDLING AND RETRY TESTS
# ==========================================================

@pytest.mark.parametrize(
    "case",
    [
        "rejected",
        "retry_limit",
        "no_revalidation",
        "retained",
    ],
)
def test_duplicate(workflow, case):

    (
        request,
        questions,
        report,
        assessment,
        corrected,
        generation_mock,
        duplicate_mock,
        revalidation_mock,
    ) = workflow

    duplicate_mock.return_value = {
        "success": True,
        "semantic_analysis_available": True,
        "matches": [
            {
                "first_index": 0,
                "second_index": 1,
                "classification": "exact_duplicate",
            }
        ],
    }

    result = c.correct_question(
        request=request,
        questions=questions,
        question_index=1,
        assessment=assessment,
    )

    checks = {
        "rejected": (
            not result["success"]
        ),

        "retry_limit": (
            generation_mock.call_count
            == c.MAX_ATTEMPTS
        ),

        "no_revalidation": (
            revalidation_mock.call_count == 0
        ),

        "retained": (
            result["questions"]
            == [
                question.model_dump(mode="json")
                for question in questions
            ]
        ),
    }

    assert checks[case], result


# ==========================================================
# 6. PROVIDER FAILURE HANDLING TESTS
# ==========================================================

@pytest.mark.parametrize(
    "case",
    [
        "safe_failure",
        "no_retry",
        "retained",
    ],
)
def test_provider_failure(workflow, case):

    (
        request,
        questions,
        report,
        assessment,
        corrected,
        generation_mock,
        duplicate_mock,
        revalidation_mock,
    ) = workflow

    generation_mock.side_effect = RuntimeError(
        "Mock provider outage"
    )

    result = c.correct_question(
        request=request,
        questions=questions,
        question_index=1,
        assessment=assessment,
    )

    checks = {
        "safe_failure": (
            not result["success"]
        ),

        "no_retry": (
            generation_mock.call_count == 1
        ),

        "retained": (
            result["questions"]
            == [
                question.model_dump(mode="json")
                for question in questions
            ]
        ),
    }

    assert checks[case], result


# ==========================================================
# 7. PROTECTED QUESTIONS AND APPROVAL STATUS
# ==========================================================

@pytest.mark.parametrize(
    "case",
    [
        "protected",
        "no_requests",
        "locked",
        "approved",
    ],
)
def test_protection(workflow, case):

    (
        request,
        questions,
        report,
        assessment,
        corrected,
        generation_mock,
        duplicate_mock,
        revalidation_mock,
    ) = workflow

    if case in ("locked", "approved"):

        with pytest.raises(ValueError):

            c.correct_question(
                request=request,
                questions=questions,
                question_index=1,
                assessment=assessment,
                approval_status=case,
            )

    else:

        questions = list(questions)

        questions[1] = questions[1].model_copy(
            update={
                "mandatory": True
            }
        )

        result = c.correct_question(
            request=request,
            questions=questions,
            question_index=1,
            assessment=assessment,
        )

        if case == "protected":

            assert not result["success"]

        else:

            assert generation_mock.call_count == 0


# ==========================================================
# 8. GROQ FALLBACK SAFETY
# ==========================================================

def test_fallback_retains_original(workflow):

    (
        request,
        questions,
        report,
        assessment,
        corrected,
        generation_mock,
        duplicate_mock,
        revalidation_mock,
    ) = workflow

    revalidation_mock.return_value = review(
        corrected,
        providers_used=["groq"],
    )

    result = c.correct_question(
        request=request,
        questions=questions,
        question_index=1,
        assessment=assessment,
    )

    assert not result["success"]

    assert generation_mock.call_count == 1

    assert result["questions"] == [
        question.model_dump(mode="json")
        for question in questions
    ]


# ==========================================================
# STANDALONE EXECUTION
# ==========================================================

if __name__ == "__main__":

    raise SystemExit(
        pytest.main(
            [
                __file__,
                "-v",
            ]
        )
    )
