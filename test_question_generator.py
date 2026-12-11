from app.schemas.interview import (
    CandidateContext,
    InterviewConfiguration,
    DomainConfiguration,
    DifficultyDistribution,
    MandatoryQuestion,
    PersonalisedQuestion,
    RecruiterPreferences,
    QuestionGenerationRequest,
)

from app.interview_intelligence.question_generator import (
    question_generator,
)


# Candidate information

candidate_context = CandidateContext(
    resume_summary=(
        "Python developer with two years of experience "
        "in machine learning and data analysis."
    ),
    jd_summary=(
        "Hiring an AI/ML developer with Python, "
        "machine learning and SQL knowledge."
    ),
    job_title="AI/ML Developer",
    candidate_skills=[
        "Python",
        "Pandas",
        "Machine Learning",
    ],
    required_skills=[
        "Python",
        "SQL",
        "Machine Learning",
    ],
    experience_years=2,
)


# Dynamic recruiter configuration

configuration = InterviewConfiguration(
    total_questions=6,
    generation_mode="hybrid",

    domains=[
        DomainConfiguration(
            domain_name="Python",
            total_questions=3,
            difficulty_mode="manual",

            difficulty_distribution=DifficultyDistribution(
                easy=1,
                medium=1,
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
            total_questions=2,
            difficulty_mode="manual",

            difficulty_distribution=DifficultyDistribution(
                easy=1,
                medium=1,
                hard=0,
            ),
        ),
    ],

    personalised_questions=[
        PersonalisedQuestion(
            question="Explain your most challenging project.",
            difficulty="medium",
        ),
    ],

    preferences=RecruiterPreferences(
        language="en",
        include_reference_answers=True,
        include_follow_up_questions=False,
    ),
)


# Build request

request = QuestionGenerationRequest(
    candidate_context=candidate_context,
    configuration=configuration,
)


# Generate interview questions

print("\nGenerating interview questions...\n")

response = question_generator.generate_interview(request)

print(response.model_dump_json(indent=4))


# Display summary

print("\n" + "=" * 50)
print("QUESTION GENERATION TEST SUMMARY")
print("=" * 50)

print("Success:", response.success)
print("Total Questions:", response.total_questions)
print("AI Questions:", response.ai_question_count)
print("Recruiter Questions:", response.manual_question_count)
print("Easy:", response.easy_count)
print("Medium:", response.medium_count)
print("Hard:", response.hard_count)
print("Providers:", response.providers_used)
print("Tokens:", response.total_tokens)
print("Processing Time:", response.processing_time_ms, "ms")
print("Approval Status:", response.approval_status)
print("Warnings:", response.warnings)


# Validation tests

assert response.success, response.warnings

assert response.total_questions == 6
assert response.ai_question_count == 4
assert response.manual_question_count == 2

assert response.easy_count == 2
assert response.medium_count == 3
assert response.hard_count == 1

assert response.approval_status == "pending_approval"

assert any(
    question.question == "Explain Python decorators."
    for question in response.questions
)

assert any(
    question.question == "Explain your most challenging project."
    for question in response.questions
)

assert all(
    question.reference_answer
    for question in response.questions
    if question.source == "ai"
)

print("\nAll Question Generator assertions passed")