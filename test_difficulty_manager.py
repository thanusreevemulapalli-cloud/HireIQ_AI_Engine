import json

from app.schemas.interview import (
    CandidateContext,
    InterviewConfiguration,
    DomainConfiguration,
    DifficultyDistribution,
    MandatoryQuestion,
    PersonalisedQuestion,
)

from app.interview_intelligence.difficulty_manager import (
    difficulty_manager,
)


# ==========================================
# SAMPLE CANDIDATE CONTEXT
# ==========================================

candidate_context = CandidateContext(

    resume_summary=(
        "Python developer with 2 years of experience "
        "in machine learning and data analysis."
    ),

    jd_summary=(
        "Hiring an AI/ML developer with Python, "
        "machine learning and model evaluation skills."
    ),

    job_title="AI/ML Developer",

    candidate_skills=[
        "Python",
        "Pandas",
        "Machine Learning",
    ],

    required_skills=[
        "Python",
        "Machine Learning",
        "Scikit-learn",
    ],

    matched_skills=[
        "Python",
        "Machine Learning",
    ],

    missing_skills=[
        "Scikit-learn",
    ],

    experience_years=2,

    ats_score=85,

    relevance_score=78,
)


# ==========================================
# RECRUITER CONFIGURATION
# ==========================================

configuration = InterviewConfiguration(

    total_questions=10,

    generation_mode="hybrid",

    domains=[

        DomainConfiguration(

            domain_name="Python",

            total_questions=4,

            difficulty_mode="manual",

            difficulty_distribution=DifficultyDistribution(
                easy=1,
                medium=2,
                hard=1,
            ),

            mandatory_questions=[

                MandatoryQuestion(
                    question="Explain Python decorators.",
                    difficulty="medium",
                ),

            ],
        ),

        DomainConfiguration(

            domain_name="Machine Learning",

            total_questions=4,

            difficulty_mode="automatic",

            mandatory_questions=[

                MandatoryQuestion(
                    question="What is overfitting?",
                    difficulty="easy",
                ),

            ],
        ),

    ],

    personalised_questions=[

        PersonalisedQuestion(
            question="Tell me about yourself.",
            difficulty="easy",
        ),

        PersonalisedQuestion(
            question="Explain your most challenging project.",
            difficulty="medium",
        ),

    ],
)


# ==========================================
# GENERATE INTERVIEW PLAN
# ==========================================

print("\nGenerating interview plan...\n")

plan = difficulty_manager.get_interview_generation_plan(
    configuration,
    candidate_context,
)

print(json.dumps(plan, indent=4))


# ==========================================
# VALIDATION TESTS
# ==========================================

assert plan["total_questions"] == 10

assert plan["manual_question_count"] == 4

assert plan["ai_question_count"] == 6

assert sum(
    plan["difficulty_distribution"].values()
) == 10

assert sum(
    task["question_count"]
    for task in plan["generation_tasks"]
) == 6


# Validate each domain

for domain in plan["domain_plans"]:

    assert sum(
        domain["difficulty_distribution"].values()
    ) == domain["total_questions"]

    assert sum(
        task["question_count"]
        for task in domain["generation_tasks"]
    ) == domain["ai_question_count"]

    for level in ("easy", "medium", "hard"):

        assert (
            domain["difficulty_distribution"][level]
            >= domain["mandatory_distribution"][level]
        )


# ==========================================
# FINAL TEST SUMMARY
# ==========================================

print("\n" + "=" * 50)

print("DIFFICULTY MANAGER TEST SUMMARY")

print("=" * 50)

print("Total Questions:", plan["total_questions"])

print("Recruiter Questions:", plan["manual_question_count"])

print("AI Questions:", plan["ai_question_count"])

print("Difficulty Distribution:", plan["difficulty_distribution"])

print(
    "Estimated Duration:",
    plan["estimated_duration_minutes"],
    "minutes",
)

for domain in plan["domain_plans"]:

    print(
        domain["domain"],
        "Recommendation Source:",
        domain["recommendation_source"],
    )

print("\nAll Difficulty Manager assertions passed")