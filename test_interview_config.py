from app.schemas.interview import (
    InterviewConfiguration,
    DomainConfiguration,
    DifficultyDistribution,
    MandatoryQuestion,
    PersonalisedQuestion,
)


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


print("Configuration validated successfully")

print("Total Questions:", configuration.total_questions)

print("Domain Questions:", configuration.domain_question_count)

print(
    "Mandatory Domain Questions:",
    configuration.mandatory_domain_question_count,
)

print(
    "Personalised Questions:",
    configuration.personalised_question_count,
)

print("Recruiter Questions:", configuration.manual_question_count)

print("AI Questions:", configuration.ai_question_count)

assert configuration.total_questions == 10
assert configuration.manual_question_count == 4
assert configuration.ai_question_count == 6

print("All configuration assertions passed")