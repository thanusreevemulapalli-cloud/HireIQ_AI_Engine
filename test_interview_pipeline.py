import json

from app.schemas.interview import QuestionGenerationRequest

from app.interview_intelligence.interview_pipeline import (
    interview_pipeline,
)


print("=" * 60)
print("COMPLETE INTERVIEW PIPELINE TEST")
print("=" * 60)


# Prepare candidate context and recruiter configuration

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
            "Python",
            "Machine Learning",
            "SQL",
            "Pandas",
        ],
        "required_skills": [
            "Python",
            "Machine Learning",
            "FastAPI",
            "SQL",
        ],
        "matched_skills": [
            "Python",
            "Machine Learning",
            "SQL",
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


# Test 1: Complete pipeline execution

print("\n1. EXECUTING COMPLETE INTERVIEW PIPELINE\n")

result = interview_pipeline.generate_interview(
    request=request,
    auto_regenerate_duplicates=True,
    enrich_reference_answers=True,
)

print(json.dumps(result, indent=4, ensure_ascii=False))

assert result["success"] is True, result.get("errors")

assert result["status"] in [
    "completed",
    "review_required",
]

assert result["approval_status"] == "pending_approval"

print("\nPipeline execution: PASSED")


# Test 2: Question count validation

print("\n2. QUESTION COUNT VALIDATION")

assert result["total_questions"] == 8
assert result["expected_questions"] == 8
assert len(result["questions"]) == 8

assert result["ai_question_count"] == 5
assert result["manual_question_count"] == 3

print("Total questions:", result["total_questions"])
print("AI questions:", result["ai_question_count"])
print("Recruiter questions:", result["manual_question_count"])

print("Question count validation: PASSED")


# Test 3: Domain validation

print("\n3. DOMAIN VALIDATION")

python_questions = [
    question
    for question in result["questions"]
    if question["domain"] == "Python"
]

ml_questions = [
    question
    for question in result["questions"]
    if question["domain"] == "Machine Learning"
]

personalised_questions = [
    question
    for question in result["questions"]
    if question["source"] == "recruiter_personalised"
]

assert len(python_questions) == 3
assert len(ml_questions) == 4
assert len(personalised_questions) == 1

print("Python questions:", len(python_questions))
print("ML questions:", len(ml_questions))
print("Personalised questions:", len(personalised_questions))

print("Domain validation: PASSED")


# Test 4: Difficulty validation

print("\n4. DIFFICULTY VALIDATION")

python_distribution = {
    "easy": 0,
    "medium": 0,
    "hard": 0,
}

for question in python_questions:

    python_distribution[question["difficulty"]] += 1

assert python_distribution == {
    "easy": 1,
    "medium": 1,
    "hard": 1,
}

assert sum(
    result["difficulty_distribution"].values()
) == 8

print("Python distribution:", python_distribution)

print(
    "Overall distribution:",
    result["difficulty_distribution"],
)

print("Difficulty validation: PASSED")


# Test 5: Recruiter question preservation

print("\n5. RECRUITER QUESTION PRESERVATION")

mandatory_questions = [
    "Explain Python decorators.",
    "What is overfitting in machine learning?",
    (
        "Describe your most challenging "
        "machine learning project."
    ),
]

for expected_question in mandatory_questions:

    matching_questions = [
        question
        for question in result["questions"]
        if question["question"] == expected_question
        and question["source"] != "ai"
    ]

    assert len(matching_questions) == 1

    assert matching_questions[0]["mandatory"] is True

    print("Preserved:", expected_question)

print("Recruiter question preservation: PASSED")


# Test 6: Reference answer coverage

print("\n6. REFERENCE ANSWER COVERAGE")

coverage = result["reference_answers"]["final_coverage"]

print(json.dumps(coverage, indent=4))

assert coverage["total_questions"] == 8

if coverage["questions_without_reference_answers"] == 0:

    assert coverage["coverage_percentage"] == 100.0

    assert result["reference_review_required"] is False

    print("Full reference answer coverage: PASSED")

else:

    assert result["reference_review_required"] is True

    assert result["status"] == "review_required"

    print("Missing answers correctly flagged for review")


# Test 7: Duplicate detection validation

print("\n7. DUPLICATE DETECTION VALIDATION")

duplicate_report = result[
    "duplicate_analysis"
]["final_report"]

assert duplicate_report["total_questions"] == 8

assert duplicate_report["total_comparisons"] == 28

if duplicate_report["regeneration_required"]:

    assert result["semantic_review_required"] is True

if not duplicate_report["semantic_analysis_available"]:

    assert result["semantic_review_required"] is True

print(
    "Exact duplicates:",
    duplicate_report["exact_duplicate_count"],
)

print(
    "Potential duplicates:",
    duplicate_report["potential_duplicate_count"],
)

print(
    "High overlap:",
    duplicate_report["high_overlap_count"],
)

print("Duplicate detection validation: PASSED")


# Test 8: Regeneration limits

print("\n8. REGENERATION LIMIT VALIDATION")

regeneration = result["regeneration"]

assert regeneration["attempted_operations"] <= 3

assert (
    regeneration["successful_regenerations"]
    <= regeneration["attempted_operations"]
)

print(json.dumps(regeneration, indent=4))

print("Regeneration limits: PASSED")


# Test 9: Recruiter preferences

print("\n9. RECRUITER PREFERENCES")

for question in result["questions"]:

    assert question["follow_up_questions"] == []

    if question["source"] == "ai":

        for topic in (
            request.configuration.preferences.excluded_topics
        ):

            assert (
                topic.casefold()
                not in question["question"].casefold()
            )

assert result["language"] == "en"

print("Recruiter preferences: PASSED")


# Test 10: Approval requirements

print("\n10. APPROVAL REQUIREMENTS")

assert result["recruiter_approval_required"] is True

assert result["approval_status"] == "pending_approval"

print("Recruiter approval required: PASSED")


# Test 11: Performance monitoring

print("\n11. STAGE-WISE PERFORMANCE")

for stage, duration in result["stage_timings"].items():

    assert duration >= 0

    print(stage, ":", duration, "ms")

assert result["processing_time_ms"] > 0

print("Performance monitoring: PASSED")


# Save structured response for backend integration

with open(
    "interview_pipeline_output.json",
    "w",
    encoding="utf-8",
) as output_file:

    json.dump(
        result,
        output_file,
        indent=4,
        ensure_ascii=False,
    )

print("\nBackend sample response saved successfully")


# Final summary

print("\n" + "=" * 60)
print("COMPLETE INTERVIEW PIPELINE TEST SUMMARY")
print("=" * 60)

print("Success:", result["success"])
print("Status:", result["status"])
print("Total questions:", result["total_questions"])
print("AI questions:", result["ai_question_count"])
print("Recruiter questions:", result["manual_question_count"])
print("Difficulty:", result["difficulty_distribution"])

print(
    "Estimated interview duration:",
    result["estimated_duration_minutes"],
    "minutes",
)

print(
    "Reference answer coverage:",
    coverage["coverage_percentage"],
    "%",
)

print(
    "Successful regenerations:",
    regeneration["successful_regenerations"],
)

print("Providers:", result["providers_used"])

print(
    "Generation and regeneration tokens:",
    result["generation_and_regeneration_tokens"],
)

print(
    "Semantic review required:",
    result["semantic_review_required"],
)

print(
    "Reference review required:",
    result["reference_review_required"],
)

print("Approval status:", result["approval_status"])

print(
    "Processing time:",
    result["processing_time_ms"],
    "ms",
)

print("Warnings:", result["warnings"])
print("Errors:", result["errors"])

print("\nAll Interview Pipeline assertions passed")