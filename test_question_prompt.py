import json

from app.schemas.interview import (
    CandidateContext,
    RecruiterPreferences,
)

from app.prompts.interview.question_generation import (
    build_question_generation_prompt,
)


candidate_context = CandidateContext(

    resume_summary=(
        "Python developer with two years of "
        "experience in machine learning."
    ),

    jd_summary=(
        "Hiring an AI/ML developer with Python, "
        "SQL and machine learning knowledge."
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
        "Scikit-learn",
    ],

    experience_years=2,
)


preferences = RecruiterPreferences(

    focus_skills=[
        "Python",
    ],

    excluded_topics=[
        "Web Development",
    ],

    language="en",

    include_reference_answers=True,

    include_follow_up_questions=False,
)


generation_task = {

    "domain": "Python",

    "difficulty": "medium",

    "question_count": 3,

    "estimated_time_minutes": 4,

    "focus_skills": [
        "OOP",
        "Exception Handling",
    ],

    "custom_instructions": (
        "Focus on practical coding scenarios."
    ),
}


existing_questions = [

    "Explain Python decorators.",

    "What is exception handling?",

    "Tell me about yourself.",
]


system_prompt, prompt = (
    build_question_generation_prompt(

        candidate_context=candidate_context,

        preferences=preferences,

        generation_task=generation_task,

        existing_questions=existing_questions,
    )
)


data = json.loads(prompt)


print("\nSYSTEM PROMPT:\n")

print(system_prompt)


print("\nGENERATION PROMPT:\n")

print(prompt)


assert data["domain"] == "Python"

assert data["difficulty"] == "medium"

assert data["question_count"] == 3

assert len(data["existing_questions"]) == 3

assert data["recruiter_preferences"]["language"] == "en"

assert data["output_requirements"]["source"] == "ai"

assert data["output_requirements"]["mandatory"] is False

assert "response_schema" in data

assert "ats_score" not in data["candidate_context"]

assert "relevance_score" not in data["candidate_context"]


print("\nAll Question Prompt assertions passed")