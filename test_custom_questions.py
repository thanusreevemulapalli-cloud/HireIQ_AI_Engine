import json

from app.schemas.interview import (
    InterviewConfiguration,
    DomainConfiguration,
    DifficultyDistribution,
    MandatoryQuestion,
    PersonalisedQuestion,
)

from app.interview_intelligence.custom_questions import (
    custom_question_manager,
)


manager = custom_question_manager


# ==========================================
# INITIAL CONFIGURATION
# ==========================================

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

            difficulty_mode="automatic",
        ),
    ],

    personalised_questions=[

        PersonalisedQuestion(

            question="Explain your most challenging project.",

            difficulty="medium",
        ),
    ],
)


print("\nINITIAL CONFIGURATION")

print(json.dumps(
    manager.get_summary(configuration),
    indent=4,
))


# ==========================================
# TEST 1: ADD DOMAIN QUESTION
# ==========================================

configuration = manager.add_domain_question(

    configuration=configuration,

    domain_name="Python",

    question=MandatoryQuestion(

        question="What is a Python list?",

        difficulty="easy",
    ),
)

assert configuration.total_questions == 6
assert configuration.manual_question_count == 3
assert configuration.ai_question_count == 3

print("\nPASS: Domain question added")


# ==========================================
# TEST 2: UPDATE DOMAIN QUESTION
# ==========================================

configuration = manager.update_domain_question(

    configuration=configuration,

    domain_name="Python",

    question_index=1,

    updates={

        "question": "Explain Python lists and tuples.",
    },
)

assert (

    configuration.domains[0].mandatory_questions[1].question

    == "Explain Python lists and tuples."
)

print("PASS: Domain question updated")


# ==========================================
# TEST 3: ADD PERSONALISED QUESTION
# ==========================================

configuration = manager.add_personalised_question(

    configuration=configuration,

    question=PersonalisedQuestion(

        question="Describe a technical challenge you solved.",

        difficulty="medium",

        required=False,

        include_in_interview=True,
    ),
)

assert configuration.total_questions == 7
assert configuration.manual_question_count == 4
assert configuration.ai_question_count == 3

print("PASS: Personalised question added")


# ==========================================
# TEST 4: EXCLUDE OPTIONAL QUESTION
# ==========================================

configuration = manager.set_personalised_question_status(

    configuration=configuration,

    question_index=1,

    include=False,
)

assert configuration.total_questions == 6

assert not configuration.personalised_questions[
    1
].include_in_interview

print("PASS: Optional question excluded")


# ==========================================
# TEST 5: INCLUDE OPTIONAL QUESTION
# ==========================================

configuration = manager.set_personalised_question_status(

    configuration=configuration,

    question_index=1,

    include=True,
)

assert configuration.total_questions == 7

print("PASS: Optional question included")


# ==========================================
# TEST 6: REORDER QUESTIONS
# ==========================================

configuration = manager.reorder_domain_questions(

    configuration=configuration,

    domain_name="Python",

    order=[1, 0],
)

assert (

    configuration.domains[0].mandatory_questions[0].question

    == "Explain Python lists and tuples."
)

print("PASS: Domain questions reordered")


configuration = manager.reorder_personalised_questions(

    configuration=configuration,

    order=[1, 0],
)

assert (

    configuration.personalised_questions[0].question

    == "Describe a technical challenge you solved."
)

print("PASS: Personalised questions reordered")


# ==========================================
# TEST 7: DUPLICATE PREVENTION
# ==========================================

try:

    manager.add_personalised_question(

        configuration=configuration,

        question=PersonalisedQuestion(

            question="Explain Python decorators.",

            difficulty="medium",
        ),
    )

except ValueError:

    print("PASS: Duplicate question rejected")

else:

    raise AssertionError(
        "Duplicate question was accepted"
    )


# ==========================================
# TEST 8: REQUIRED QUESTION PROTECTION
# ==========================================

try:

    manager.set_personalised_question_status(

        configuration=configuration,

        question_index=1,

        include=False,
    )

except ValueError:

    print("PASS: Required question exclusion rejected")

else:

    raise AssertionError(
        "Required question was excluded"
    )


# ==========================================
# TEST 9: DELETE DOMAIN QUESTION
# ==========================================

configuration = manager.delete_domain_question(

    configuration=configuration,

    domain_name="Python",

    question_index=0,
)

assert configuration.ai_question_count == 4

print("PASS: Domain question deleted")


# ==========================================
# TEST 10: DELETE PERSONALISED QUESTION
# ==========================================

configuration = manager.delete_personalised_question(

    configuration=configuration,

    question_index=0,
)

assert configuration.total_questions == 6
assert configuration.manual_question_count == 2
assert configuration.ai_question_count == 4

print("PASS: Personalised question deleted")


# ==========================================
# FINAL SUMMARY
# ==========================================

print("\n" + "=" * 50)

print("CUSTOM QUESTION MANAGER TEST SUMMARY")

print("=" * 50)

print(json.dumps(
    manager.get_summary(configuration),
    indent=4,
))

print("\nAll Custom Question Manager assertions passed")