import time
import unicodedata
from collections import Counter

from app.schemas.interview import (
    QuestionGenerationRequest,
    QuestionGenerationResponse,
    InterviewQuestion,
    GeneratedQuestionBatch,
)

from app.interview_intelligence.difficulty_manager import (
    difficulty_manager,
)

from app.prompts.interview.question_generation import (
    build_question_generation_prompt,
)

from app.core.model_router import model_router
from app.utils.logger import logger


# ==========================================
# QUESTION GENERATOR
# ==========================================

class QuestionGenerator:

    def __init__(self):

        self.batch_size = 3
        self.max_batch_attempts = 2

    # ======================================
    # NORMALIZE QUESTIONS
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
    # COLLECT RECRUITER QUESTIONS
    # ======================================

    def collect_recruiter_questions(
        self,
        request: QuestionGenerationRequest,
    ) -> list[InterviewQuestion]:

        questions = []

        configuration = request.configuration

        # Mandatory domain questions

        for domain in configuration.domains:

            for question in domain.mandatory_questions:

                difficulty_config = (
                    difficulty_manager.get_difficulty_config(
                        question.difficulty
                    )
                )

                questions.append(

                    InterviewQuestion(

                        question=question.question,

                        domain=domain.domain_name,

                        difficulty=question.difficulty,

                        category=question.category,

                        source="recruiter_domain",

                        mandatory=True,

                        target_skills=question.target_skills,

                        reference_answer=(
                            question.reference_answer
                        ),

                        evaluation_criteria=(
                            question.evaluation_criteria
                        ),

                        estimated_time_minutes=(
                            difficulty_config[
                                "estimated_time_minutes"
                            ]
                        ),
                    )
                )

        # Personalised recruiter questions

        for question in configuration.personalised_questions:

            if not question.include_in_interview:
                continue

            difficulty_config = (
                difficulty_manager.get_difficulty_config(
                    question.difficulty
                )
            )

            questions.append(

                InterviewQuestion(

                    question=question.question,

                    domain=None,

                    difficulty=question.difficulty,

                    category=question.category,

                    source="recruiter_personalised",

                    mandatory=question.required,

                    reference_answer=(
                        question.reference_answer
                    ),

                    evaluation_criteria=(
                        question.evaluation_criteria
                    ),

                    estimated_time_minutes=(
                        difficulty_config[
                            "estimated_time_minutes"
                        ]
                    ),
                )
            )

        return questions

    # ======================================
    # VALIDATE GENERATED QUESTIONS
    # ======================================

    def validate_generated_question(

        self,

        question: InterviewQuestion,

        generation_task: dict,

        request: QuestionGenerationRequest,

        existing_questions: list[InterviewQuestion],

    ) -> bool:

        if question.difficulty != generation_task["difficulty"]:
            return False

        if question.domain != generation_task["domain"]:
            return False

        if question.source != "ai":
            return False

        if question.mandatory:
            return False

        normalized = self.normalize_question(
            question.question
        )

        if not normalized:
            return False

        existing_normalized = {

            self.normalize_question(item.question)

            for item in existing_questions
        }

        if normalized in existing_normalized:
            return False

        preferences = request.configuration.preferences

        # Validate reference answer

        if preferences.include_reference_answers:

            if (
                not question.reference_answer
                or not question.reference_answer.strip()
            ):
                return False

        # Validate excluded topics

        question_text = question.question.casefold()

        for topic in preferences.excluded_topics:

            if topic.strip() and topic.casefold() in question_text:
                return False

        return True

    # ======================================
    # GENERATE A SINGLE BATCH
    # ======================================

    def generate_batch(

        self,

        request: QuestionGenerationRequest,

        generation_task: dict,

        existing_questions: list[InterviewQuestion],

    ) -> tuple[list[InterviewQuestion], str | None, int]:

        preferences = request.configuration.preferences

        system_prompt, prompt = (
            build_question_generation_prompt(

                candidate_context=request.candidate_context,

                preferences=preferences,

                generation_task=generation_task,

                existing_questions=[
                    question.question
                    for question in existing_questions
                ],
            )
        )

        response = model_router.generate(

            task=generation_task["task"],

            prompt=prompt,

            system_prompt=system_prompt,

            json_mode=True,

            schema=GeneratedQuestionBatch,
        )

        if not response.success or not response.content:

            logger.warning(
                "Question generation batch failed"
            )

            return [], response.provider, response.total_tokens

        try:

            batch = GeneratedQuestionBatch.model_validate_json(
                response.content
            )

        except Exception as error:

            logger.warning(
                "Question batch parsing failed: %s",
                type(error).__name__,
            )

            return [], response.provider, response.total_tokens

        validated_questions = []

        for question in batch.questions:

            if len(validated_questions) >= generation_task[
                "question_count"
            ]:
                break

            if not self.validate_generated_question(

                question=question,

                generation_task=generation_task,

                request=request,

                existing_questions=(
                    existing_questions + validated_questions
                ),

            ):
                continue

            # Enforce trusted application metadata

            question = question.model_copy(

                update={

                    "domain": generation_task["domain"],

                    "difficulty": generation_task["difficulty"],

                    "source": "ai",

                    "mandatory": False,

                    "estimated_time_minutes": (
                        generation_task["estimated_time_minutes"]
                    ),
                }
            )

            if not preferences.include_reference_answers:

                question = question.model_copy(

                    update={

                        "reference_answer": None,

                        "expected_keywords": [],

                        "evaluation_criteria": [],
                    }
                )

            if not preferences.include_follow_up_questions:

                question = question.model_copy(

                    update={
                        "follow_up_questions": []
                    }
                )

            validated_questions.append(question)

        return (

            validated_questions,

            response.provider,

            response.total_tokens,
        )

    # ======================================
    # EXECUTE DOMAIN GENERATION TASK
    # ======================================

    def execute_generation_task(

        self,

        request: QuestionGenerationRequest,

        generation_task: dict,

        existing_questions: list[InterviewQuestion],

    ) -> tuple[list[InterviewQuestion], list[str], int]:

        generated_questions = []

        providers_used = []

        total_tokens = 0

        required_count = generation_task["question_count"]

        while len(generated_questions) < required_count:

            remaining = (
                required_count - len(generated_questions)
            )

            batch_target = min(
                self.batch_size,
                remaining,
            )

            batch_questions = []

            for attempt in range(self.max_batch_attempts):

                batch_task = generation_task.copy()

                batch_task["question_count"] = (
                    batch_target - len(batch_questions)
                )

                questions, provider, tokens = (
                    self.generate_batch(

                        request=request,

                        generation_task=batch_task,

                        existing_questions=(
                            existing_questions
                            + generated_questions
                            + batch_questions
                        ),
                    )
                )

                total_tokens += tokens

                if questions and provider:

                    if provider not in providers_used:
                        providers_used.append(provider)

                batch_questions.extend(questions)

                if len(batch_questions) >= batch_target:
                    break

            generated_questions.extend(batch_questions)

            if len(batch_questions) < batch_target:

                logger.warning(
                    "Unable to complete requested question batch"
                )

                break

        return (

            generated_questions,

            providers_used,

            total_tokens,
        )

    # ======================================
    # VALIDATE FINAL INTERVIEW PLAN
    # ======================================

    def validate_final_interview(

        self,

        questions: list[InterviewQuestion],

        plan: dict,

    ) -> list[str]:

        warnings = []

        if len(questions) != plan["total_questions"]:

            warnings.append(
                "Generated question count does not match "
                "the requested interview count."
            )

        difficulty_counts = Counter(

            question.difficulty

            for question in questions
        )

        for difficulty in ("easy", "medium", "hard"):

            expected = plan["difficulty_distribution"][difficulty]

            actual = difficulty_counts[difficulty]

            if actual != expected:

                warnings.append(
                    f"Difficulty mismatch: {difficulty}. "
                    f"Expected {expected}, received {actual}."
                )

        for domain_plan in plan["domain_plans"]:

            domain_name = domain_plan["domain"]

            domain_questions = [

                question

                for question in questions

                if question.domain == domain_name
            ]

            if len(domain_questions) != domain_plan["total_questions"]:

                warnings.append(
                    f"Question count mismatch for {domain_name}."
                )

            domain_counts = Counter(
                question.difficulty
                for question in domain_questions
            )

            for difficulty in ("easy", "medium", "hard"):

                expected = domain_plan[
                    "difficulty_distribution"
                ][difficulty]

                if domain_counts[difficulty] != expected:

                    warnings.append(
                        f"Difficulty mismatch for "
                        f"{domain_name}: {difficulty}."
                    )

        ai_count = sum(
            question.source == "ai"
            for question in questions
        )

        manual_count = len(questions) - ai_count

        if ai_count != plan["ai_question_count"]:

            warnings.append(
                "AI question count mismatch."
            )

        if manual_count != plan["manual_question_count"]:

            warnings.append(
                "Recruiter question count mismatch."
            )

        return warnings

    # ======================================
    # MAIN INTERVIEW GENERATION METHOD
    # ======================================

    def generate_interview(

        self,

        request: QuestionGenerationRequest,

    ) -> QuestionGenerationResponse:

        start_time = time.perf_counter()

        warnings = []

        providers_used = []

        total_tokens = 0

        logger.info(
            "Interview question generation started"
        )

        # Step 1: Generate difficulty plan

        plan = difficulty_manager.get_interview_generation_plan(

            configuration=request.configuration,

            candidate_context=request.candidate_context,
        )

        # Step 2: Collect recruiter questions

        questions = self.collect_recruiter_questions(
            request
        )

        # Preserve recruiter questions even if duplicated

        normalized_questions = [

            self.normalize_question(question.question)

            for question in questions
        ]

        if len(normalized_questions) != len(
            set(normalized_questions)
        ):

            warnings.append(
                "Duplicate recruiter questions detected. "
                "Recruiter review is required."
            )

        # Step 3: Generate remaining AI questions

        for generation_task in plan["generation_tasks"]:

            generated, providers, tokens = (
                self.execute_generation_task(

                    request=request,

                    generation_task=generation_task,

                    existing_questions=questions,
                )
            )

            questions.extend(generated)

            total_tokens += tokens

            for provider in providers:

                if provider not in providers_used:
                    providers_used.append(provider)

            if len(generated) != generation_task["question_count"]:

                warnings.append(
                    "Incomplete AI generation for "
                    f"{generation_task['domain']} "
                    f"({generation_task['difficulty']})."
                )

        # Step 4: Validate final interview

        validation_warnings = self.validate_final_interview(

            questions=questions,

            plan=plan,
        )

        warnings.extend(validation_warnings)

        success = not validation_warnings

        # Step 5: Calculate final statistics

        counts = Counter(

            question.difficulty

            for question in questions
        )

        ai_count = sum(

            question.source == "ai"

            for question in questions
        )

        manual_count = len(questions) - ai_count

        processing_time_ms = round(

            (time.perf_counter() - start_time) * 1000,

            2,
        )

        logger.info(

            "Interview generation completed | "
            "success=%s | total=%s | ai=%s | recruiter=%s",

            success,

            len(questions),

            ai_count,

            manual_count,
        )

        # Step 6: Return structured response

        return QuestionGenerationResponse(

            success=success,

            total_questions=len(questions),

            easy_count=counts["easy"],

            medium_count=counts["medium"],

            hard_count=counts["hard"],

            ai_question_count=ai_count,

            manual_question_count=manual_count,

            approval_status=(
                "pending_approval"
                if success
                else "draft"
            ),

            questions=questions,

            providers_used=providers_used,

            total_tokens=total_tokens,

            processing_time_ms=processing_time_ms,

            warnings=warnings,
        )


# ==========================================
# SHARED QUESTION GENERATOR INSTANCE
# ==========================================

question_generator = QuestionGenerator()