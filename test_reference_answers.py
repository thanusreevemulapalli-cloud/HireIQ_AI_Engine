import json

from app.schemas.interview import InterviewQuestion

from app.interview_intelligence.reference_answers import (
    reference_answer_generator,
)


generator = reference_answer_generator


# ==========================================
# SAMPLE INTERVIEW QUESTIONS
# ==========================================

questions = [

    InterviewQuestion(

        question="Explain Python decorators.",

        domain="Python",

        difficulty="medium",

        category="technical",

        source="recruiter_domain",

        mandatory=True,

        target_skills=["Python"],
    ),

    InterviewQuestion(

        question="Explain your most challenging project.",

        difficulty="medium",

        category="personalised",

        source="recruiter_personalised",

        mandatory=True,
    ),

    InterviewQuestion(

        question="What is overfitting?",

        domain="Machine Learning",

        difficulty="easy",

        category="technical",

        source="ai",

        reference_answer=(
            "Overfitting occurs when a model learns "
            "training data too closely and performs "
            "poorly on unseen data."
        ),

        expected_keywords=[
            "generalization",
            "training data",
        ],

        evaluation_criteria=[
            "Explains poor generalization",
        ],
    ),
]


# ==========================================
# INITIAL COVERAGE
# ==========================================

print("\nINITIAL REFERENCE ANSWER COVERAGE")

print(json.dumps(
    generator.get_coverage(questions),
    indent=4,
))


# ==========================================
# GENERATE MISSING REFERENCE ANSWERS
# ==========================================

print("\nGenerating recruiter reference answers...\n")

enriched_questions, warnings = generator.enrich_questions(

    questions=questions,

    language="en",

    overwrite=False,

    recruiter_only=True,
)


# ==========================================
# DISPLAY RESULTS
# ==========================================

for index, question in enumerate(enriched_questions):

    print(f"\nQUESTION {index + 1}")

    print(question.model_dump_json(indent=4))


# ==========================================
# FINAL COVERAGE
# ==========================================

coverage = generator.get_coverage(
    enriched_questions
)

print("\n" + "=" * 50)

print("REFERENCE ANSWER TEST SUMMARY")

print("=" * 50)

print(json.dumps(
    coverage,
    indent=4,
))

print("Warnings:", warnings)


# ==========================================
# VALIDATION TESTS
# ==========================================

assert len(enriched_questions) == 3

assert not warnings, warnings

assert all(

    question.reference_answer

    for question in enriched_questions
)

assert all(

    question.evaluation_criteria

    for question in enriched_questions
)

assert coverage["coverage_percentage"] == 100.0


# Verify original AI answer was preserved

assert (

    enriched_questions[2].reference_answer

    == questions[2].reference_answer
)


# Verify original questions were not modified

assert questions[0].reference_answer is None

assert questions[1].reference_answer is None


# Verify recruiter question metadata was preserved

for original, enriched in zip(
    questions,
    enriched_questions,
):

    assert original.question == enriched.question

    assert original.source == enriched.source

    assert original.difficulty == enriched.difficulty

    assert original.mandatory == enriched.mandatory


print("\nAll Reference Answer Generator assertions passed")