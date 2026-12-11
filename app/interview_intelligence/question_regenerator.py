import time
import unicodedata

from app.schemas.interview import (
    QuestionGenerationRequest,
    InterviewQuestion,
    GeneratedQuestionBatch,
)

from app.core.model_router import model_router

from app.interview_intelligence.difficulty_manager import (
    difficulty_manager,
)

from app.interview_intelligence.duplicate_detector import (
    duplicate_detector,
)

from app.prompts.interview.question_generation import (
    build_question_generation_prompt,
)

from app.utils.logger import logger


class QuestionRegenerator:

    def __init__(self):

        self.max_attempts = 2

    @staticmethod
    def normalize_question(text: str) -> str:

        return " ".join(
            unicodedata.normalize(
                "NFC",
                text,
            ).split()
        )

    def regenerate_question(
        self,
        request: QuestionGenerationRequest,
        questions: list[InterviewQuestion],
        question_index: int,
        custom_instructions: str | None = None,
        approval_status: str = "draft",
    ) -> dict:

        start_time = time.perf_counter()

        if approval_status not in (
            "draft",
            "pending_approval",
        ):
            raise ValueError(
                "Only draft or pending-approval "
                "interviews can be modified"
            )

        if (
            type(question_index) is not int
            or question_index < 0
            or question_index >= len(questions)
        ):
            raise ValueError("Invalid question index")

        if len(questions) != (
            request.configuration.total_questions
        ):
            raise ValueError(
                "Question count does not match configuration"
            )

        original_question = questions[question_index]

        if duplicate_detector.is_protected(
            original_question
        ):
            raise ValueError(
                "Recruiter-provided questions cannot "
                "be regenerated automatically"
            )

        preferences = request.configuration.preferences

        domain_config = next(
            (
                domain
                for domain in request.configuration.domains
                if domain.domain_name
                == original_question.domain
            ),
            None,
        )

        if domain_config is None:
            raise ValueError(
                "Original question domain not found"
            )

        difficulty_config = (
            difficulty_manager.get_difficulty_config(
                original_question.difficulty
            )
        )

        combined_instructions = "\n".join(
            instruction
            for instruction in [
                domain_config.custom_instructions,
                custom_instructions,
                (
                    "Generate a new question with the same "
                    f"category: {original_question.category}. "
                    "Do not repeat the original question."
                ),
            ]
            if instruction
        )

        generation_task = {
            "domain": original_question.domain,
            "difficulty": original_question.difficulty,
            "task": difficulty_config["task"],
            "description": difficulty_config["description"],
            "estimated_time_minutes":
                difficulty_config["estimated_time_minutes"],
            "preferred_provider":
                difficulty_config["preferred_provider"],
            "question_count": 1,
            "focus_skills": list(
                dict.fromkeys(
                    domain_config.focus_skills
                    + original_question.target_skills
                )
            ),
            "custom_instructions": combined_instructions,
        }

        existing_questions = [
            question.question
            for question in questions
        ]

        normalized_existing = {
            self.normalize_question(text)
            for text in existing_questions
        }

        providers_used = []
        total_tokens = 0
        warnings = []

        logger.info(
            "Question regeneration started "
            "| index=%s | difficulty=%s",
            question_index,
            original_question.difficulty,
        )

        for attempt in range(self.max_attempts):

            system_prompt, prompt = (
                build_question_generation_prompt(
                    candidate_context=request.candidate_context,
                    preferences=preferences,
                    generation_task=generation_task,
                    existing_questions=existing_questions,
                )
            )

            response = model_router.generate(
                task=generation_task["task"],
                prompt=prompt,
                system_prompt=system_prompt,
                json_mode=True,
                schema=GeneratedQuestionBatch,
            )

            if response.provider not in providers_used:
                providers_used.append(response.provider)

            total_tokens += response.total_tokens

            if not response.success or not response.content:

                warnings.append(
                    "Question generation provider failed"
                )

                # The shared router already handles
                # provider retries and fallback.
                break

            try:

                batch = (
                    GeneratedQuestionBatch.model_validate_json(
                        response.content
                    )
                )

            except ValueError:

                warnings.append(
                    "Invalid generated question response"
                )

                continue

            if len(batch.questions) != 1:

                warnings.append(
                    "Expected exactly one replacement question"
                )

                continue

            replacement = batch.questions[0]

            if (
                replacement.domain
                != original_question.domain

                or replacement.difficulty
                != original_question.difficulty

                or replacement.category
                != original_question.category

                or replacement.source != "ai"

                or replacement.mandatory
            ):

                warnings.append(
                    "Replacement question metadata mismatch"
                )

                continue

            normalized_replacement = (
                self.normalize_question(
                    replacement.question
                )
            )

            if normalized_replacement in normalized_existing:

                warnings.append(
                    "Replacement question is an exact duplicate"
                )

                continue

            if any(
                topic.strip()
                and topic.casefold()
                in replacement.question.casefold()
                for topic in preferences.excluded_topics
            ):

                warnings.append(
                    "Replacement contains an excluded topic"
                )

                continue

            if preferences.include_reference_answers:

                if not (
                    replacement.reference_answer
                    and replacement.reference_answer.strip()
                ):

                    warnings.append(
                        "Replacement reference answer missing"
                    )

                    continue

            replacement_data = replacement.model_dump()

            replacement_data["estimated_time_minutes"] = (
                original_question.estimated_time_minutes
            )

            if not preferences.include_reference_answers:

                replacement_data["reference_answer"] = None
                replacement_data["expected_keywords"] = []
                replacement_data["evaluation_criteria"] = []

            if not preferences.include_follow_up_questions:

                replacement_data["follow_up_questions"] = []

            replacement = InterviewQuestion.model_validate(
                replacement_data
            )

            # Check against the complete original question
            # set, including the question being replaced.
            comparison_questions = (
                questions + [replacement]
            )

            # The duplicate detector accepts at most
            # 50 questions per analysis.
            if len(comparison_questions) > 50:

                comparison_batches = [
                    questions[:49] + [replacement],
                    questions[49:] + [replacement],
                ]

            else:

                comparison_batches = [
                    comparison_questions
                ]

            reject_replacement = False
            semantic_review_required = False

            for comparison_batch in comparison_batches:

                duplicate_report = (
                    duplicate_detector.analyze_questions(
                        comparison_batch
                    )
                )

                if not duplicate_report[
                    "semantic_analysis_available"
                ]:

                    warnings.extend(
                        duplicate_report["warnings"]
                    )

                    semantic_review_required = True

                replacement_index = (
                    len(comparison_batch) - 1
                )

                for match in duplicate_report["matches"]:

                    if replacement_index not in (
                        match["first_index"],
                        match["second_index"],
                    ):
                        continue

                    if match["classification"] in (
                        "exact_duplicate",
                        "potential_duplicate",
                    ):

                        reject_replacement = True

                    elif match["classification"] == (
                        "high_overlap"
                    ):

                        semantic_review_required = True

            if reject_replacement:

                warnings.append(
                    "Replacement has potential duplicate overlap"
                )

                existing_questions.append(
                    replacement.question
                )

                normalized_existing.add(
                    normalized_replacement
                )

                continue

            updated_questions = [
                question.model_copy(deep=True)
                for question in questions
            ]

            updated_questions[question_index] = replacement

            if semantic_review_required:

                warnings.append(
                    "Replacement requires recruiter "
                    "semantic-overlap review"
                )

            processing_time = round(
                (time.perf_counter() - start_time) * 1000,
                2,
            )

            logger.info(
                "Question regeneration completed "
                "| index=%s | attempts=%s",
                question_index,
                attempt + 1,
            )

            return {
                "success": True,
                "question_index": question_index,
                "original_question":
                    original_question.model_dump(),
                "replacement_question":
                    replacement.model_dump(),
                "questions": [
                    question.model_dump()
                    for question in updated_questions
                ],
                "total_questions": len(updated_questions),
                "approval_status": "pending_approval",
                "semantic_review_required":
                    semantic_review_required,
                "providers_used": providers_used,
                "total_tokens": total_tokens,
                "attempts": attempt + 1,
                "processing_time_ms": processing_time,
                "warnings": list(dict.fromkeys(warnings)),
            }

        logger.warning(
            "Question regeneration unsuccessful "
            "| index=%s",
            question_index,
        )

        return {
            "success": False,
            "question_index": question_index,
            "original_question":
                original_question.model_dump(),
            "replacement_question": None,
            "questions": [
                question.model_dump()
                for question in questions
            ],
            "total_questions": len(questions),
            "approval_status": approval_status,
            "providers_used": providers_used,
            "total_tokens": total_tokens,
            "attempts": attempt + 1,
            "processing_time_ms": round(
                (time.perf_counter() - start_time) * 1000,
                2,
            ),
            "warnings": list(dict.fromkeys(warnings)),
        }


# Shared singleton instance
question_regenerator = QuestionRegenerator()