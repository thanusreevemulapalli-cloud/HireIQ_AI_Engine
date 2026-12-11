import unicodedata

from app.schemas.interview import (
    InterviewConfiguration,
    MandatoryQuestion,
    PersonalisedQuestion,
)

from app.utils.logger import logger


# ==========================================
# CUSTOM QUESTION MANAGER
# ==========================================

class CustomQuestionManager:

    # ======================================
    # NORMALIZE QUESTION TEXT
    # ======================================

    def normalize_question(self, question: str) -> str:

        question = unicodedata.normalize(
            "NFKC", question
        ).casefold()

        question = "".join(
            char
            for char in question
            if not unicodedata.category(char).startswith("P")
        )

        return " ".join(question.split())

    # ======================================
    # FIND DOMAIN
    # ======================================

    def find_domain(
        self,
        configuration: InterviewConfiguration,
        domain_name: str,
    ) -> int:

        for index, domain in enumerate(
            configuration.domains
        ):

            if (
                domain.domain_name.strip().casefold()
                == domain_name.strip().casefold()
            ):

                return index

        raise ValueError("Domain not found")

    # ======================================
    # VALIDATE QUESTION INDEX
    # ======================================

    def validate_index(
        self,
        index: int,
        total: int,
    ) -> None:

        if type(index) is not int or not 0 <= index < total:

            raise IndexError(
                "Invalid question index"
            )

    # ======================================
    # COLLECT EXISTING QUESTIONS
    # ======================================

    def get_existing_questions(
        self,
        configuration: InterviewConfiguration,
    ) -> list[str]:

        questions = []

        for domain in configuration.domains:

            for question in domain.mandatory_questions:

                questions.append(question.question)

        for question in configuration.personalised_questions:

            questions.append(question.question)

        return questions

    # ======================================
    # VALIDATE DUPLICATES
    # ======================================

    def validate_duplicates(
        self,
        configuration: InterviewConfiguration,
    ) -> None:

        seen = set()

        for question in self.get_existing_questions(
            configuration
        ):

            normalized = self.normalize_question(
                question
            )

            if not normalized:

                raise ValueError(
                    "Question cannot be empty"
                )

            if normalized in seen:

                raise ValueError(
                    "Duplicate recruiter question detected"
                )

            seen.add(normalized)

    # ======================================
    # REVALIDATE CONFIGURATION
    # ======================================

    def validate_configuration(
        self,
        data: dict,
    ) -> InterviewConfiguration:

        configuration = (
            InterviewConfiguration.model_validate(data)
        )

        self.validate_duplicates(configuration)

        return configuration

    # ======================================
    # ADD MANDATORY DOMAIN QUESTION
    # ======================================

    def add_domain_question(

        self,

        configuration: InterviewConfiguration,

        domain_name: str,

        question: MandatoryQuestion,

    ) -> InterviewConfiguration:

        index = self.find_domain(
            configuration,
            domain_name,
        )

        domain = configuration.domains[index]

        if len(domain.mandatory_questions) >= domain.total_questions:

            raise ValueError(
                "Domain question capacity reached"
            )

        data = configuration.model_dump()

        data["domains"][index][
            "mandatory_questions"
        ].append(
            question.model_dump()
        )

        result = self.validate_configuration(data)

        logger.info(
            "Recruiter domain question added"
        )

        return result

    # ======================================
    # UPDATE MANDATORY DOMAIN QUESTION
    # ======================================

    def update_domain_question(

        self,

        configuration: InterviewConfiguration,

        domain_name: str,

        question_index: int,

        updates: dict,

    ) -> InterviewConfiguration:

        domain_index = self.find_domain(
            configuration,
            domain_name,
        )

        domain = configuration.domains[domain_index]

        self.validate_index(
            question_index,
            len(domain.mandatory_questions),
        )

        data = configuration.model_dump()

        question_data = data["domains"][domain_index][
            "mandatory_questions"
        ][question_index]

        question_data.update(updates)

        validated_question = (
            MandatoryQuestion.model_validate(
                question_data
            )
        )

        data["domains"][domain_index][
            "mandatory_questions"
        ][question_index] = validated_question.model_dump()

        result = self.validate_configuration(data)

        logger.info(
            "Recruiter domain question updated"
        )

        return result

    # ======================================
    # DELETE MANDATORY DOMAIN QUESTION
    # ======================================

    def delete_domain_question(

        self,

        configuration: InterviewConfiguration,

        domain_name: str,

        question_index: int,

    ) -> InterviewConfiguration:

        domain_index = self.find_domain(
            configuration,
            domain_name,
        )

        self.validate_index(
            question_index,
            len(
                configuration.domains[
                    domain_index
                ].mandatory_questions
            ),
        )

        data = configuration.model_dump()

        data["domains"][domain_index][
            "mandatory_questions"
        ].pop(question_index)

        result = self.validate_configuration(data)

        logger.info(
            "Recruiter domain question deleted"
        )

        return result

    # ======================================
    # ADD PERSONALISED QUESTION
    # ======================================

    def add_personalised_question(

        self,

        configuration: InterviewConfiguration,

        question: PersonalisedQuestion,

    ) -> InterviewConfiguration:

        data = configuration.model_dump()

        data["personalised_questions"].append(
            question.model_dump()
        )

        if question.include_in_interview:

            data["total_questions"] += 1

        result = self.validate_configuration(data)

        logger.info(
            "Recruiter personalised question added"
        )

        return result

    # ======================================
    # UPDATE PERSONALISED QUESTION
    # ======================================

    def update_personalised_question(

        self,

        configuration: InterviewConfiguration,

        question_index: int,

        updates: dict,

    ) -> InterviewConfiguration:

        self.validate_index(

            question_index,

            len(configuration.personalised_questions),
        )

        original = configuration.personalised_questions[
            question_index
        ]

        question_data = original.model_dump()

        question_data.update(updates)

        updated = PersonalisedQuestion.model_validate(
            question_data
        )

        data = configuration.model_dump()

        data["personalised_questions"][
            question_index
        ] = updated.model_dump()

        # Adjust total if inclusion status changes

        data["total_questions"] += (

            int(updated.include_in_interview)

            - int(original.include_in_interview)
        )

        result = self.validate_configuration(data)

        logger.info(
            "Recruiter personalised question updated"
        )

        return result

    # ======================================
    # DELETE PERSONALISED QUESTION
    # ======================================

    def delete_personalised_question(

        self,

        configuration: InterviewConfiguration,

        question_index: int,

    ) -> InterviewConfiguration:

        self.validate_index(

            question_index,

            len(configuration.personalised_questions),
        )

        data = configuration.model_dump()

        removed = data[
            "personalised_questions"
        ].pop(question_index)

        if removed["include_in_interview"]:

            data["total_questions"] -= 1

        result = self.validate_configuration(data)

        logger.info(
            "Recruiter personalised question deleted"
        )

        return result

    # ======================================
    # INCLUDE OR EXCLUDE OPTIONAL QUESTION
    # ======================================

    def set_personalised_question_status(

        self,

        configuration: InterviewConfiguration,

        question_index: int,

        include: bool,

    ) -> InterviewConfiguration:

        if type(include) is not bool:

            raise ValueError(
                "Include status must be a boolean"
            )

        self.validate_index(

            question_index,

            len(configuration.personalised_questions),
        )

        question = configuration.personalised_questions[
            question_index
        ]

        if question.required and not include:

            raise ValueError(
                "Required questions cannot be excluded"
            )

        return self.update_personalised_question(

            configuration=configuration,

            question_index=question_index,

            updates={
                "include_in_interview": include,
            },
        )

    # ======================================
    # VALIDATE REORDERING
    # ======================================

    def validate_order(

        self,

        order: list[int],

        total: int,

    ) -> None:

        if (

            len(order) != total

            or any(type(index) is not int for index in order)

            or sorted(order) != list(range(total))

        ):

            raise ValueError(
                "Order must contain every question index exactly once"
            )

    # ======================================
    # REORDER DOMAIN QUESTIONS
    # ======================================

    def reorder_domain_questions(

        self,

        configuration: InterviewConfiguration,

        domain_name: str,

        order: list[int],

    ) -> InterviewConfiguration:

        domain_index = self.find_domain(
            configuration,
            domain_name,
        )

        data = configuration.model_dump()

        questions = data["domains"][domain_index][
            "mandatory_questions"
        ]

        self.validate_order(
            order,
            len(questions),
        )

        data["domains"][domain_index][
            "mandatory_questions"
        ] = [

            questions[index]

            for index in order
        ]

        return self.validate_configuration(data)

    # ======================================
    # REORDER PERSONALISED QUESTIONS
    # ======================================

    def reorder_personalised_questions(

        self,

        configuration: InterviewConfiguration,

        order: list[int],

    ) -> InterviewConfiguration:

        data = configuration.model_dump()

        questions = data["personalised_questions"]

        self.validate_order(
            order,
            len(questions),
        )

        data["personalised_questions"] = [

            questions[index]

            for index in order
        ]

        return self.validate_configuration(data)

    # ======================================
    # GET QUESTION SUMMARY
    # ======================================

    def get_summary(

        self,

        configuration: InterviewConfiguration,

    ) -> dict:

        domain_summary = []

        for domain in configuration.domains:

            domain_summary.append({

                "domain": domain.domain_name,

                "total_questions": domain.total_questions,

                "mandatory_questions": (
                    domain.manual_question_count
                ),

                "remaining_ai_questions": (
                    domain.ai_question_count
                ),

                "difficulty_mode": (
                    domain.difficulty_mode
                ),
            })

        selected_personalised = sum(

            question.include_in_interview

            for question in configuration.personalised_questions
        )

        return {

            "generation_mode": (
                configuration.generation_mode
            ),

            "total_questions": (
                configuration.total_questions
            ),

            "mandatory_domain_questions": (
                configuration.mandatory_domain_question_count
            ),

            "personalised_questions": (
                len(configuration.personalised_questions)
            ),

            "selected_personalised_questions": (
                selected_personalised
            ),

            "excluded_personalised_questions": (

                len(configuration.personalised_questions)

                - selected_personalised
            ),

            "manual_question_count": (
                configuration.manual_question_count
            ),

            "ai_question_count": (
                configuration.ai_question_count
            ),

            "domains": domain_summary,
        }


# ==========================================
# SHARED INSTANCE
# ==========================================

custom_question_manager = CustomQuestionManager()