
import json
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

import pytest

from app.schemas.interview import (
    InterviewQuestion,
    QuestionGenerationRequest,
)

from app.schemas.api import InterviewGenerationAPIResponse

from app.interview_intelligence.interview_pipeline import (
    interview_pipeline as pipeline,
)

from test_ai_api import request_data


ROOT = Path(__file__).resolve().parent


def load_fixture(fixture, fallback):

    path = ROOT / "tests" / "fixtures" / fixture

    if not path.exists():
        path = ROOT / fallback

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


@pytest.fixture
def setup_data():

    request = QuestionGenerationRequest.model_validate(
        request_data
    )

    generation = load_fixture(
        "interview_generation_baseline.json",
        "live_ai_api_output.json",
    )

    quality = load_fixture(
        "hybrid_quality_baseline.json",
        "hybrid_quality_report.json",
    )

    questions = [
        InterviewQuestion.model_validate(item)
        for item in generation["questions"]
    ]

    return request, questions, quality


def clean_duplicate_report():

    return {
        "success": True,
        "status": "completed",
        "warnings": [],
        "exact_duplicate_count": 0,
        "potential_duplicate_count": 0,
        "high_overlap_count": 0,
        "regeneration_required": False,
        "regeneration_indices": [],
        "review_required": False,
        "semantic_analysis_available": True,
        "matches": [],
    }


@pytest.mark.parametrize(
    "scenario",
    [
        "normal",
        "quality_disabled",
        "correction_disabled",
        "quality_failure",
        "fallback_only",
        "mixed_providers",
        "incomplete_validation",
        "critical_issue",
        "correction_failure",
        "successful_correction",
        "rollback_incomplete",
        "rollback_critical",
        "rollback_fallback",
        "rollback_exception",
        "rollback_low_confidence",
        "rollback_missing_confidence",
        "rollback_unresolved_issues",
        "rollback_low_score",
        "rollback_identity_mismatch",
        "rollback_missing_assessment",
        "rollback_mixed_providers",
        "rollback_incorrect_answer",
    ],
)
def test_integrated_pipeline(setup_data, scenario):

    request, questions, quality = setup_data

    original = [
        q.model_dump(mode="json")
        for q in questions
    ]

    generation_result = SimpleNamespace(
        success=True,
        questions=questions,
        warnings=[],
        providers_used=["groq"],
        total_tokens=1000,
    )

    corrected = [
        q.model_copy(deep=True)
        for q in questions
    ]

    corrected[1].question = (
        "Explain two causes of Random Forest "
        "overfitting and how to reduce them."
    )

    corrected[1].reference_answer = (
        "Excessive tree depth and insufficient "
        "training data can contribute to overfitting. "
        "Limit tree depth and validate performance "
        "using suitable cross-validation."
    )

    correction = {
        "success": True,
        "successful_corrections": 1,
        "questions": [
            q.model_dump(mode="json")
            for q in corrected
        ],
        "providers_used": ["gemini"],
        "reported_total_tokens": 500,
        "warnings": [],
    }

    final_quality = {
        "success": True,
        "validation_completed": True,
        "critical_review_count": 0,
        "review_required": False,
        "providers_used": ["gemini"],
        "regeneration_indices": [],
        "reported_total_tokens": 300,
        "warnings": [],
        "question_results": [
            {
                "question_index": 1,
                "question": corrected[1].question,
                "confidence": "high",
                "status": "quality_screening_passed",
                "quality_score": 95.0,
                "technical_verdict": "appears_correct",
                "missing_validation_layers": [],
                "issues": [],
            }
        ],
    }

    if scenario == "fallback_only":
        quality["providers_used"] = ["groq"]

    elif scenario == "mixed_providers":
        quality["providers_used"] = ["gemini", "groq"]

    elif scenario == "incomplete_validation":
        quality["validation_completed"] = False

    elif scenario == "critical_issue":
        quality["critical_review_count"] = 1

    elif scenario == "correction_failure":
        correction["success"] = False
        correction["successful_corrections"] = 0

    elif scenario == "rollback_incomplete":
        final_quality["validation_completed"] = False

    elif scenario == "rollback_critical":
        final_quality["critical_review_count"] = 1

    elif scenario == "rollback_fallback":
        final_quality["providers_used"] = ["groq"]

    assessment = final_quality["question_results"][0]

    if scenario == "rollback_low_confidence":

        assessment["confidence"] = "low"

    elif scenario == "rollback_missing_confidence":

        del assessment["confidence"]

    elif scenario == "rollback_unresolved_issues":

        assessment["issues"] = [
            {
                "severity": "high",
                "dimension": "technical_accuracy",
                "description": "Unresolved technical issue",
                "advisory_only": False,
            }
        ]

    elif scenario == "rollback_low_score":

        assessment["quality_score"] = 75.0

    elif scenario == "rollback_identity_mismatch":

        assessment["question"] = "Unrelated question"

    elif scenario == "rollback_missing_assessment":

        final_quality["question_results"] = []

    elif scenario == "rollback_mixed_providers":

        final_quality["providers_used"] = [
            "gemini", "groq"
        ]

    elif scenario == "rollback_incorrect_answer":

        assessment["technical_verdict"] = "incorrect"

    quality_responses = [quality, final_quality]

    if scenario == "quality_failure":
        quality_responses = [
            RuntimeError("Simulated validation failure")
        ]

    elif scenario == "rollback_exception":
        quality_responses = [
            quality,
            RuntimeError("Simulated revalidation failure"),
        ]

    with (
        patch(
            "app.interview_intelligence.interview_pipeline."
            "question_generator.generate_interview",
            return_value=generation_result,
        ),
        patch(
            "app.interview_intelligence.interview_pipeline."
            "duplicate_detector.analyze_questions",
            return_value=clean_duplicate_report(),
        ),
        patch(
            "app.interview_intelligence.interview_pipeline."
            "hybrid_quality_validator.validate_questions",
            side_effect=quality_responses,
        ) as quality_mock,
        patch(
            "app.interview_intelligence.interview_pipeline."
            "question_corrector.correct_interview",
            return_value=correction,
        ) as correction_mock,
    ):

        result = pipeline.generate_interview(
            request=request,
            auto_regenerate_duplicates=False,
            enrich_reference_answers=False,
            enable_quality_validation=(
                scenario != "quality_disabled"
            ),
            auto_correct_questions=(
                scenario not in {
                    "normal",
                    "correction_disabled",
                }
            ),
        )

    # Validate the actual API response contract.

    response = InterviewGenerationAPIResponse.model_validate(
        result
    )

    assert response.success is True
    assert response.total_questions == len(questions)
    assert response.approval_status == "pending_approval"
    assert response.recruiter_approval_required is True

    assert response.quality_review_required is True

    # Original input must never be modified.

    assert [
        q.model_dump(mode="json")
        for q in questions
    ] == original

    no_correction_scenarios = {
        "normal",
        "quality_disabled",
        "correction_disabled",
        "quality_failure",
        "fallback_only",
        "mixed_providers",
        "incomplete_validation",
        "critical_issue",
    }

    if scenario in no_correction_scenarios:

        correction_mock.assert_not_called()

    if scenario == "quality_disabled":

        quality_mock.assert_not_called()

    if scenario == "successful_correction":

        correction_mock.assert_called_once()

        assert result["quality_correction"]["report"][
            "applied"
        ] is True

        assert response.questions[1].question == (
            corrected[1].question
        )

        assert quality_mock.call_count == 2

    else:

        assert [
            q.model_dump(mode="json")
            for q in response.questions
        ] == original

    if scenario.startswith("rollback_"):

        assert result["quality_correction"]["report"][
            "applied"
        ] is False

        assert quality_mock.call_count == 2

    if scenario == "correction_failure":

        assert result["quality_correction"]["report"][
            "applied"
        ] is False

    assert result["status"] == "review_required"
