import json
from unittest.mock import patch

from app.schemas.interview import InterviewQuestion
from app.interview_intelligence.duplicate_detector import (
    duplicate_detector,
)
from app.core.embedding_service import embedding_service


print("=" * 60)
print("SEMANTIC DUPLICATE DETECTOR TEST")
print("=" * 60)


# Sample interview questions

questions = [
    InterviewQuestion(
        question="What is overfitting in machine learning?",
        domain="Machine Learning",
        difficulty="easy",
        category="technical",
        source="recruiter_domain",
        mandatory=True,
    ),

    InterviewQuestion(
        question="What is overfitting in machine learning?",
        domain="Machine Learning",
        difficulty="easy",
        category="technical",
        source="ai",
    ),

    InterviewQuestion(
        question="Explain the concept of overfitting in ML.",
        domain="Machine Learning",
        difficulty="easy",
        category="technical",
        source="ai",
    ),

    InterviewQuestion(
        question="How can you prevent overfitting?",
        domain="Machine Learning",
        difficulty="medium",
        category="technical",
        source="ai",
    ),

    InterviewQuestion(
        question="Explain Python decorators.",
        domain="Python",
        difficulty="medium",
        category="technical",
        source="recruiter_domain",
        mandatory=True,
    ),

    InterviewQuestion(
        question="Explain Python decorators.",
        domain="Python",
        difficulty="medium",
        category="technical",
        source="recruiter_personalised",
        mandatory=True,
    ),

    InterviewQuestion(
        question="What is supervised learning?",
        domain="Machine Learning",
        difficulty="easy",
        category="technical",
        source="ai",
    ),

    InterviewQuestion(
        question="What is unsupervised learning?",
        domain="Machine Learning",
        difficulty="easy",
        category="technical",
        source="ai",
    ),
]


# Preserve original questions for mutation testing

original_questions = [
    question.model_dump()
    for question in questions
]


# Test 1: Complete semantic analysis

print("\n1. COMPLETE DUPLICATE ANALYSIS")

result = duplicate_detector.analyze_questions(
    questions,
    include_related=True,
)

print(json.dumps(result, indent=4))

assert result["success"] is True
assert result["status"] == "completed"
assert result["total_questions"] == 8
assert result["total_comparisons"] == 28
assert result["semantic_analysis_available"] is True

print("Complete duplicate analysis: PASSED")


# Test 2: Exact duplicate detection

print("\n2. EXACT DUPLICATE DETECTION")

assert result["exact_duplicate_count"] == 2

exact_matches = [
    match
    for match in result["matches"]
    if match["classification"] == "exact_duplicate"
]

for match in exact_matches:

    print(
        "Duplicate pair:",
        match["first_index"],
        match["second_index"],
    )

    print("Action:", match["action"])

assert len(exact_matches) == 2

print("Exact duplicate detection: PASSED")


# Test 3: AI question regeneration recommendation

print("\n3. AI REGENERATION RECOMMENDATION")

assert result["regeneration_required"] is True
assert result["regeneration_indices"] == [1]

print(
    "Recommended regeneration indices:",
    result["regeneration_indices"],
)

print("AI regeneration recommendation: PASSED")


# Test 4: Recruiter question protection

print("\n4. RECRUITER QUESTION PROTECTION")

protected_indices = [0, 4, 5]

for index in protected_indices:

    assert index not in result["regeneration_indices"]

protected_match = next(
    match
    for match in exact_matches
    if match["first_index"] == 4
    and match["second_index"] == 5
)

assert protected_match["action"] == "recruiter_review"

assert protected_match["regeneration_index"] is None

print("Recruiter questions preserved")

print("Recruiter question protection: PASSED")


# Test 5: Related but distinct concepts

print("\n5. RELATED CONCEPT DETECTION")

related_match = next(
    (
        match
        for match in result["matches"]
        if match["first_index"] == 6
        and match["second_index"] == 7
    ),
    None,
)

if related_match:

    print("Similarity:", related_match["similarity"])
    print("Classification:", related_match["classification"])
    print("Action:", related_match["action"])

assert 6 not in result["regeneration_indices"]
assert 7 not in result["regeneration_indices"]

print("Distinct concepts preserved: PASSED")


# Test 6: Empty and single-question input

print("\n6. EDGE CASE TESTING")

empty_result = duplicate_detector.analyze_questions([])

assert empty_result["total_questions"] == 0
assert empty_result["total_comparisons"] == 0
assert empty_result["matches"] == []

single_result = duplicate_detector.analyze_questions(
    [questions[0]]
)

assert single_result["total_questions"] == 1
assert single_result["total_comparisons"] == 0
assert single_result["matches"] == []

print("Edge case testing: PASSED")


# Test 7: Embedding failure fallback

print("\n7. EMBEDDING FAILURE FALLBACK")

with patch.object(
    embedding_service,
    "calculate_similarity_matrix",
    side_effect=RuntimeError(
        "Simulated embedding model failure"
    ),
):

    fallback_result = (
        duplicate_detector.analyze_questions(
            questions
        )
    )

    assert fallback_result["success"] is True

    assert fallback_result["status"] == "degraded"

    assert (
        fallback_result["semantic_analysis_available"]
        is False
    )

    assert fallback_result["exact_duplicate_count"] == 2

    assert fallback_result["regeneration_indices"] == [1]

    assert len(fallback_result["warnings"]) > 0

    print(
        json.dumps(
            fallback_result["warnings"],
            indent=4,
        )
    )

print("Embedding failure fallback: PASSED")


# Test 8: Original question preservation

print("\n8. ORIGINAL QUESTION PRESERVATION")

current_questions = [
    question.model_dump()
    for question in questions
]

assert original_questions == current_questions

print("Original question preservation: PASSED")


# Test 9: Invalid input validation

print("\n9. INVALID INPUT VALIDATION")

invalid_inputs = [
    None,
    "Invalid input",
    [123],
    [questions[0]] * 51,
]

for invalid_input in invalid_inputs:

    try:

        duplicate_detector.analyze_questions(
            invalid_input
        )

    except ValueError:

        print("Invalid input rejected")

    else:

        raise AssertionError(
            "Invalid input was accepted"
        )

print("Invalid input validation: PASSED")


# Final summary

print("\n" + "=" * 60)
print("DUPLICATE DETECTOR TEST SUMMARY")
print("=" * 60)

print("Total questions:", result["total_questions"])
print("Total comparisons:", result["total_comparisons"])
print("Exact duplicates:", result["exact_duplicate_count"])
print("Potential duplicates:", result["potential_duplicate_count"])
print("High overlap:", result["high_overlap_count"])
print("Related pairs:", result["related_count"])
print("Regeneration indices:", result["regeneration_indices"])
print("Recruiter review required:", result["review_required"])
print("Processing time:", result["processing_time_ms"], "ms")

print("\nAll Duplicate Detector assertions passed")