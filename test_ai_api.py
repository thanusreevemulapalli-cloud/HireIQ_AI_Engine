
import json
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.schemas.interview import QuestionGenerationRequest


client = TestClient(app)

API_PREFIX = "/api/v1/interview"

API_KEY = (
    settings.AI_SERVICE_API_KEY
    .get_secret_value()
    .strip()
)

assert API_KEY, "AI service API key is not configured"

HEADERS = {
    "X-API-Key": API_KEY
}


# ==========================================================
# TEST UTILITIES
# ==========================================================

passed = 0
failed = 0


def run_test(name, test_function):

    global passed, failed

    try:

        test_function()

        passed += 1

        print(f"PASS: {name}")

    except Exception as exc:

        failed += 1

        print(
            f"FAIL: {name} "
            f"({type(exc).__name__})"
        )


def check(condition, message):

    if not condition:
        raise AssertionError(message)


def post(endpoint, payload):

    return client.post(
        f"{API_PREFIX}/{endpoint}",
        json=payload,
        headers=HEADERS,
    )


# ==========================================================
# SYNTHETIC CANDIDATE CONTEXT
# ==========================================================

request_data = {
    "candidate_context": {
        "resume_summary": (
            "Junior AI/ML engineer with Python, "
            "machine learning and SQL experience."
        ),
        "jd_summary": (
            "Hiring a junior AI/ML engineer "
            "with strong Python fundamentals."
        ),
        "job_title": "AI/ML Engineer",
        "candidate_skills": [
            "Python",
            "Machine Learning",
            "SQL"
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
        "total_questions": 2,
        "generation_mode": "ai",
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
                "focus_skills": ["Python"],
                "mandatory_questions": []
            }
        ],
        "personalised_questions": [],
        "preferences": {
            "language": "en",
            "include_reference_answers": True,
            "include_follow_up_questions": False
        }
    }
}

request_data = (
    QuestionGenerationRequest
    .model_validate(request_data)
    .model_dump(mode="json")
)


# ==========================================================
# SYNTHETIC QUESTIONS
# ==========================================================

questions = [
    {
        "question": "What is a Python list?",
        "domain": "Python",
        "difficulty": "easy",
        "category": "technical",
        "source": "ai",
        "mandatory": False,
        "target_skills": ["Python"],
        "reference_answer": (
            "A list is an ordered, mutable collection."
        ),
        "expected_keywords": [
            "ordered",
            "mutable"
        ],
        "evaluation_criteria": [
            "Explain list characteristics."
        ],
        "follow_up_questions": [],
        "estimated_time_minutes": 2
    },
    {
        "question": (
            "Explain how Python decorators work."
        ),
        "domain": "Python",
        "difficulty": "medium",
        "category": "technical",
        "source": "ai",
        "mandatory": False,
        "target_skills": ["Python"],
        "reference_answer": (
            "Decorators wrap functions to extend "
            "their behavior."
        ),
        "expected_keywords": [
            "wrapper",
            "function"
        ],
        "evaluation_criteria": [
            "Explain function wrapping."
        ],
        "follow_up_questions": [],
        "estimated_time_minutes": 4
    }
]


# ==========================================================
# 1. SYSTEM HEALTH
# ==========================================================

def test_health():

    response = client.get("/api/v1/health")

    check(response.status_code == 200, "Health failed")

    check(
        response.json()["status"] == "running",
        "Unexpected health status"
    )


# ==========================================================
# 2. SYSTEM READINESS
# ==========================================================

def test_readiness():

    response = client.get("/api/v1/ready")

    check(
        response.status_code == 200,
        "Service is not ready"
    )

    check(
        response.json()["authentication_configured"],
        "Authentication is not configured"
    )


# ==========================================================
# 3. MISSING AUTHENTICATION
# ==========================================================

def test_missing_authentication():

    response = client.post(
        f"{API_PREFIX}/difficulty",
        json={"request": request_data}
    )

    check(
        response.status_code == 401,
        "Missing authentication was not rejected"
    )


# ==========================================================
# 4. INVALID AUTHENTICATION
# ==========================================================

def test_invalid_authentication():

    response = client.post(
        f"{API_PREFIX}/difficulty",
        json={"request": request_data},
        headers={"X-API-Key": "invalid-key"}
    )

    check(
        response.status_code == 401,
        "Invalid authentication was not rejected"
    )


# ==========================================================
# 5. INVALID REQUEST VALIDATION
# ==========================================================

def test_invalid_payload():

    response = post("difficulty", {})

    check(
        response.status_code == 422,
        "Invalid payload was not rejected"
    )

    check(
        response.json()["error_code"] == "VALIDATION_ERROR",
        "Unexpected validation response"
    )


# ==========================================================
# 6. DIFFICULTY ENDPOINT
# Real deterministic execution; no provider calls expected
# ==========================================================

def test_difficulty():

    response = post(
        "difficulty",
        {"request": request_data}
    )

    check(
        response.status_code == 200,
        "Difficulty endpoint failed"
    )

    data = response.json()

    check(data["total_questions"] == 2, "Incorrect count")

    check(
        data["difficulty_distribution"] == {
            "easy": 1,
            "medium": 1,
            "hard": 0
        },
        "Incorrect difficulty distribution"
    )

    check(
        data["estimated_duration_minutes"] == 6,
        "Incorrect estimated duration"
    )


# ==========================================================
# 7. GENERATION ENDPOINT
# ==========================================================

def test_generation():

    mock_result = {
        "success": True,
        "status": "completed",
        "approval_status": "pending_approval",
        "total_questions": 2,
        "expected_questions": 2,
        "ai_question_count": 2,
        "manual_question_count": 0,
        "difficulty_distribution": {
            "easy": 1,
            "medium": 1,
            "hard": 0
        },
        "estimated_duration_minutes": 6,
        "language": "en",
        "generation_mode": "ai",
        "questions": questions,
        "providers_used": ["gemini", "groq"],
        "generation_and_regeneration_tokens": 0,
        "stage_timings": {},
        "processing_time_ms": 10.0,
        "warnings": [],
        "errors": []
    }

    with patch(
        "app.routes.interview.interview_pipeline.generate_interview",
        return_value=mock_result
    ) as mocked:

        response = post(
            "generate",
            {"request": request_data}
        )

        check(
            response.status_code == 200,
            "Generation endpoint failed"
        )

        check(
            response.json()["total_questions"] == 2,
            "Incorrect question count"
        )

        mocked.assert_called_once()


# ==========================================================
# 8. DUPLICATE DETECTION ENDPOINT
# ==========================================================

def test_duplicates():

    mock_result = {
        "success": True,
        "status": "completed",
        "total_questions": 2,
        "total_comparisons": 1,
        "semantic_analysis_available": True,
        "exact_duplicate_count": 0,
        "potential_duplicate_count": 0,
        "high_overlap_count": 0,
        "related_count": 0,
        "regeneration_required": False,
        "regeneration_indices": [],
        "review_required": False,
        "matches": [],
        "thresholds": {
            "potential_duplicate": 0.95,
            "high_overlap": 0.85,
            "related": 0.75
        },
        "processing_time_ms": 5.0,
        "warnings": []
    }

    with patch(
        "app.routes.interview.duplicate_detector.analyze_questions",
        return_value=mock_result
    ) as mocked:

        response = post(
            "duplicates",
            {
                "questions": questions,
                "include_related": False
            }
        )

        check(
            response.status_code == 200,
            "Duplicate detection endpoint failed"
        )

        check(
            response.json()["exact_duplicate_count"] == 0,
            "Unexpected duplicate count"
        )

        mocked.assert_called_once()


# ==========================================================
# 9. REFERENCE ANSWER ENDPOINT
# ==========================================================

def test_reference_answer():

    mock_result = {
        "reference_answer": (
            "A Python list is an ordered, "
            "mutable collection."
        ),
        "expected_keywords": [
            "ordered",
            "mutable"
        ],
        "evaluation_criteria": [
            "Explain list properties."
        ],
        "alternative_answers": []
    }

    with patch(
        "app.routes.interview.reference_answer_generator.generate_reference_answer",
        return_value=mock_result
    ) as mocked:

        response = post(
            "reference-answer",
            {
                "question": "What is a Python list?",
                "difficulty": "easy",
                "domain": "Python",
                "category": "technical",
                "target_skills": ["Python"],
                "language": "en"
            }
        )

        check(
            response.status_code == 200,
            "Reference answer endpoint failed"
        )

        check(
            bool(response.json()["reference_answer"]),
            "Reference answer is empty"
        )

        mocked.assert_called_once()


# ==========================================================
# 10. QUESTION REGENERATION ENDPOINT
# ==========================================================

def test_regeneration():

    replacement = {
        **questions[0],
        "question": "How do Python tuples differ from lists?",
        "reference_answer": (
            "Tuples are immutable, while lists are mutable."
        ),
        "expected_keywords": [
            "immutable",
            "mutable"
        ]
    }

    mock_result = {
        "success": True,
        "question_index": 0,
        "original_question": questions[0],
        "replacement_question": replacement,
        "questions": [
            replacement,
            questions[1]
        ],
        "total_questions": 2,
        "approval_status": "draft",
        "semantic_review_required": False,
        "providers_used": ["groq"],
        "total_tokens": 0,
        "attempts": 1,
        "processing_time_ms": 5.0,
        "warnings": []
    }

    with patch(
        "app.routes.interview.question_regenerator.regenerate_question",
        return_value=mock_result
    ) as mocked:

        response = post(
            "regenerate",
            {
                "request": request_data,
                "questions": questions,
                "question_index": 0,
                "approval_status": "draft"
            }
        )

        check(
            response.status_code == 200,
            "Regeneration endpoint failed"
        )

        check(
            response.json()["total_questions"] == 2,
            "Question count changed"
        )

        check(
            response.json()["replacement_question"]["question"]
            == replacement["question"],
            "Replacement question mismatch"
        )

        mocked.assert_called_once()


# ==========================================================
# RUN ALL TESTS
# ==========================================================

if __name__ == "__main__":

    print("\n" + "=" * 60)
    print("HIREIQ AI ENGINE - API SMOKE TEST")
    print("=" * 60 + "\n")

    tests = [
        ("System health", test_health),
        ("System readiness", test_readiness),
        ("Missing authentication", test_missing_authentication),
        ("Invalid authentication", test_invalid_authentication),
        ("Request validation", test_invalid_payload),
        ("Difficulty recommendation", test_difficulty),
        ("Interview generation", test_generation),
        ("Duplicate detection", test_duplicates),
        ("Reference answer generation", test_reference_answer),
        ("Question regeneration", test_regeneration)
    ]

    for name, function in tests:
        run_test(name, function)

    print("\n" + "=" * 60)
    print(f"Total tests : {passed + failed}")
    print(f"Passed      : {passed}")
    print(f"Failed      : {failed}")
    print("=" * 60)

    report = {
        "total_tests": passed + failed,
        "passed": passed,
        "failed": failed,
        "success": failed == 0,
        "test_type": "API smoke testing",
        "live_provider_testing": False
    }

    output_path = Path("ai_api_test_report.json")

    output_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print(f"\nReport saved: {output_path}")

    if failed:
        raise SystemExit(1)

    print("\nAll API smoke tests passed successfully!")
