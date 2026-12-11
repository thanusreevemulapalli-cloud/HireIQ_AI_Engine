import time

from app.schemas.interview import (
    QuestionGenerationRequest,
    InterviewQuestion,
)

from app.interview_intelligence.question_generator import (
    question_generator,
)

from app.interview_intelligence.question_regenerator import (
    question_regenerator,
)

from app.interview_intelligence.duplicate_detector import (
    duplicate_detector,
)

from app.interview_intelligence.reference_answers import (
    reference_answer_generator,
)

from app.interview_intelligence.difficulty_manager import (
    difficulty_manager,
)

from app.utils.logger import logger

from app.core.embedding_service import embedding_service

from app.interview_intelligence.hybrid_quality_validator import (
    hybrid_quality_validator,
)

from app.interview_intelligence.question_corrector import (
    question_corrector,
)


class InterviewPipeline:

    def __init__(self):

        self.max_regeneration_operations = 3
        self.max_quality_corrections = 1

    def validate_final_questions(
        self,
        request: QuestionGenerationRequest,
        questions: list[InterviewQuestion],
        original_questions: list[InterviewQuestion],
    ) -> list[str]:

        errors = []

        configuration = request.configuration

        if len(questions) != configuration.total_questions:

            errors.append(
                "Final question count does not match configuration"
            )

        ai_count = sum(
            question.source == "ai"
            for question in questions
        )

        manual_count = len(questions) - ai_count

        if ai_count != configuration.ai_question_count:

            errors.append("AI question count mismatch")

        if manual_count != configuration.manual_question_count:

            errors.append("Recruiter question count mismatch")

        original_distribution = (
            difficulty_manager.count_questions(
                original_questions
            )
        )

        final_distribution = (
            difficulty_manager.count_questions(
                questions
            )
        )

        if original_distribution != final_distribution:

            errors.append(
                "Difficulty distribution changed during processing"
            )

        for domain in configuration.domains:

            domain_questions = [
                question
                for question in questions
                if question.domain == domain.domain_name
            ]

            if len(domain_questions) != domain.total_questions:

                errors.append(
                    f"Question count mismatch in domain: "
                    f"{domain.domain_name}"
                )

            original_domain_questions = [
                question
                for question in original_questions
                if question.domain == domain.domain_name
            ]

            if (
                difficulty_manager.count_questions(
                    domain_questions
                )
                != difficulty_manager.count_questions(
                    original_domain_questions
                )
            ):

                errors.append(
                    f"Difficulty distribution mismatch in domain: "
                    f"{domain.domain_name}"
                )

        # Ensure recruiter questions remain in their
        # original positions with their original metadata.

        protected_fields = [
            "question",
            "domain",
            "difficulty",
            "category",
            "source",
            "mandatory",
            "target_skills",
            "estimated_time_minutes",
        ]

        for index, original in enumerate(original_questions):

            if not duplicate_detector.is_protected(original):
                continue

            if index >= len(questions):

                errors.append(
                    f"Protected question missing at index {index}"
                )

                continue

            current = questions[index]

            for field in protected_fields:

                if (
                    getattr(original, field)
                    != getattr(current, field)
                ):

                    errors.append(
                        f"Protected question modified at "
                        f"index {index}: {field}"
                    )

        return errors

    @embedding_service.request_scope()
    def generate_interview(
        self,
        request: QuestionGenerationRequest,
        auto_regenerate_duplicates: bool = True,
        enrich_reference_answers: bool = True,
        enable_quality_validation: bool = True,
        auto_correct_questions: bool = True,
    ) -> dict:

        start_time = time.perf_counter()

        warnings = []
        errors = []
        providers_used = set()

        total_tokens = 0
        regeneration_count = 0
        regeneration_attempts = 0

        stage_timings = {}

        logger.info("Interview pipeline started")

        # --------------------------------------------
        # STAGE 1: QUESTION GENERATION
        # --------------------------------------------

        stage_start = time.perf_counter()

        generation_result = (
            question_generator.generate_interview(
                request
            )
        )

        stage_timings["question_generation_ms"] = round(
            (time.perf_counter() - stage_start) * 1000,
            2,
        )

        warnings.extend(generation_result.warnings)

        providers_used.update(
            generation_result.providers_used
        )

        total_tokens += generation_result.total_tokens

        questions = [
            question.model_copy(deep=True)
            for question in generation_result.questions
        ]

        original_questions = [
            question.model_copy(deep=True)
            for question in questions
        ]

        if not generation_result.success:

            logger.warning(
                "Interview pipeline stopped "
                "| stage=question_generation"
            )

            return {
                "success": False,
                "status": "generation_failed",
                "approval_status": "draft",
                "total_questions": len(questions),
                "expected_questions":
                    request.configuration.total_questions,
                "questions": [
                    question.model_dump()
                    for question in questions
                ],
                "providers_used": sorted(providers_used),
                "total_tokens": total_tokens,
                "warnings": warnings,
                "errors": [
                    "Initial interview generation incomplete"
                ],
                "stage_timings": stage_timings,
                "processing_time_ms": round(
                    (time.perf_counter() - start_time) * 1000,
                    2,
                ),
            }

        # --------------------------------------------
        # STAGE 2: DUPLICATE DETECTION
        # --------------------------------------------

        stage_start = time.perf_counter()

        duplicate_report = (
            duplicate_detector.analyze_questions(
                questions
            )
        )

        warnings.extend(
            duplicate_report["warnings"]
        )

        initial_duplicate_summary = {
            "exact_duplicate_count":
                duplicate_report["exact_duplicate_count"],
            "potential_duplicate_count":
                duplicate_report["potential_duplicate_count"],
            "high_overlap_count":
                duplicate_report["high_overlap_count"],
        }

        stage_timings["initial_duplicate_detection_ms"] = round(
            (time.perf_counter() - stage_start) * 1000,
            2,
        )

        # --------------------------------------------
        # STAGE 3: AUTOMATIC DUPLICATE REGENERATION
        # --------------------------------------------

        stage_start = time.perf_counter()

        regeneration_history = []
        attempted_indices = set()

        if auto_regenerate_duplicates:

            while (
                duplicate_report["regeneration_required"]
                and regeneration_attempts
                < self.max_regeneration_operations
            ):

                available_indices = [
                    index
                    for index in duplicate_report[
                        "regeneration_indices"
                    ]
                    if index not in attempted_indices
                ]

                if not available_indices:
                    break

                question_index = available_indices[0]

                attempted_indices.add(question_index)

                regeneration_attempts += 1

                regeneration_result = (
                    question_regenerator.regenerate_question(
                        request=request,
                        questions=questions,
                        question_index=question_index,
                        custom_instructions=(
                            "Replace this duplicate question "
                            "with a distinct, job-relevant question."
                        ),
                        approval_status="pending_approval",
                    )
                )

                providers_used.update(
                    regeneration_result["providers_used"]
                )

                total_tokens += (
                    regeneration_result["total_tokens"]
                )

                warnings.extend(
                    regeneration_result["warnings"]
                )

                regeneration_history.append({
                    "question_index": question_index,
                    "success":
                        regeneration_result["success"],
                    "original_question":
                        regeneration_result[
                            "original_question"
                        ]["question"],
                    "replacement_question": (
                        regeneration_result[
                            "replacement_question"
                        ]["question"]
                        if regeneration_result["success"]
                        else None
                    ),
                    "attempts":
                        regeneration_result["attempts"],
                    "processing_time_ms":
                        regeneration_result[
                            "processing_time_ms"
                        ],
                })

                if regeneration_result["success"]:

                    questions = [
                        InterviewQuestion.model_validate(
                            question
                        )
                        for question in regeneration_result[
                            "questions"
                        ]
                    ]

                    regeneration_count += 1

                    # Recalculate after every successful
                    # replacement to avoid stale indices.

                    duplicate_report = (
                        duplicate_detector.analyze_questions(
                            questions
                        )
                    )

                    warnings.extend(
                        duplicate_report["warnings"]
                    )

                else:

                    warnings.append(
                        f"Unable to regenerate question "
                        f"at index {question_index}"
                    )

        if duplicate_report["regeneration_required"]:

            warnings.append(
                "Unresolved exact duplicates require "
                "recruiter review"
            )

        stage_timings["duplicate_regeneration_ms"] = round(
            (time.perf_counter() - stage_start) * 1000,
            2,
        )

        # --------------------------------------------
        # STAGE 4: REFERENCE ANSWER ENRICHMENT
        # --------------------------------------------

        stage_start = time.perf_counter()

        preferences = request.configuration.preferences

        initial_coverage = (
            reference_answer_generator.get_coverage(
                questions
            )
        )

        if (
            enrich_reference_answers
            and preferences.include_reference_answers
        ):

            questions, enrichment_warnings = (
                reference_answer_generator.enrich_questions(
                    questions=questions,
                    language=preferences.language,
                    overwrite=False,
                    recruiter_only=False,
                )
            )

            warnings.extend(enrichment_warnings)

        final_coverage = (
            reference_answer_generator.get_coverage(
                questions
            )
        )

        if (
            preferences.include_reference_answers
            and final_coverage["questions_without_reference_answers"]
            > 0
        ):

            warnings.append(
                "Some questions are missing reference answers"
            )

        stage_timings["reference_enrichment_ms"] = round(
            (time.perf_counter() - stage_start) * 1000,
            2,
        )


        # --------------------------------------------
        # STAGE 5: HYBRID QUALITY VALIDATION
        # --------------------------------------------

        quality_report = None

        correction_report = None

        quality_review_required = False

        quality_tokens = 0

        correction_tokens = 0

        stage_start = time.perf_counter()

        if enable_quality_validation:

            try:

                quality_report = (
                    hybrid_quality_validator.validate_questions(
                        questions=questions,
                        candidate_context=request.candidate_context,
                        configuration=request.configuration,
                    )
                )

                providers_used.update(
                    quality_report.get("providers_used", [])
                )

                quality_tokens += quality_report.get(
                    "reported_total_tokens", 0
                )

                warnings.extend(
                    quality_report.get("warnings", [])
                )

                quality_review_required = (
                    not quality_report.get("success", False)
                    or not quality_report.get(
                        "validation_completed", False
                    )
                    or quality_report.get(
                        "review_required", True
                    )
                    or set(quality_report.get(
                        "providers_used", []
                    )) != {"gemini"}
                )

            except Exception as exc:

                quality_review_required = True

                warnings.append(
                    "Hybrid quality validation unavailable: "
                    + type(exc).__name__
                )

                logger.warning(
                    "Quality validation unavailable | error=%s",
                    type(exc).__name__,
                )

        else:

            quality_review_required = True

            warnings.append(
                "Hybrid quality validation was disabled."
            )

        stage_timings["quality_validation_ms"] = round(
            (time.perf_counter() - stage_start) * 1000,
            2,
        )

        # --------------------------------------------
        # STAGE 6: SELECTIVE QUESTION CORRECTION
        # --------------------------------------------

        stage_start = time.perf_counter()

        if (
            enable_quality_validation
            and auto_correct_questions
            and quality_report is not None
            and quality_report.get("success", False)
            and quality_report.get(
                "validation_completed", False
            )
            and not quality_report.get(
                "critical_review_count", 0
            )
            and set(quality_report.get(
                "providers_used", []
            )) == {"gemini"}
            and quality_report.get(
                "regeneration_indices", []
            )
        ):

            before_correction = [
                question.model_copy(deep=True)
                for question in questions
            ]

            try:

                correction_report = (
                    question_corrector.correct_interview(
                        request=request,
                        questions=[
                            question.model_copy(deep=True)
                            for question in questions
                        ],
                        hybrid_report=quality_report,
                        approval_status="draft",
                        max_corrections=self.max_quality_corrections,
                    )
                )

                providers_used.update(
                    correction_report.get(
                        "providers_used", []
                    )
                )

                correction_tokens += correction_report.get(
                    "reported_total_tokens", 0
                )

                warnings.extend(
                    correction_report.get("warnings", [])
                )

                if correction_report.get(
                    "successful_corrections", 0
                ):

                    proposed_questions = [
                        InterviewQuestion.model_validate(item)
                        for item in correction_report["questions"]
                    ]

                    correction_errors = (
                        self.validate_final_questions(
                            request=request,
                            questions=proposed_questions,
                            original_questions=before_correction,
                        )
                    )

                    # All protected questions must remain
                    # completely unchanged during correction.

                    for index, original in enumerate(
                        before_correction
                    ):

                        if index >= len(proposed_questions):
                            break

                        if duplicate_detector.is_protected(
                            original
                        ):

                            if (
                                original.model_dump(mode="json")
                                != proposed_questions[index]
                                .model_dump(mode="json")
                            ):

                                correction_errors.append(
                                    "Protected question changed "
                                    f"at index {index}."
                                )

                    if correction_errors:

                        warnings.extend(correction_errors)

                        warnings.append(
                            "Quality corrections rejected; "
                            "original questions retained."
                        )

                        correction_report["applied"] = False

                    else:

                        questions = proposed_questions

                        correction_report["applied"] = True

                else:

                    correction_report["applied"] = False

                # Corrections always require recruiter review.

                quality_review_required = True

            except Exception as exc:

                questions = before_correction

                quality_review_required = True

                if correction_report is not None:

                    correction_report["applied"] = False

                warnings.append(
                    "Question correction unavailable: "
                    + type(exc).__name__
                )

                logger.warning(
                    "Quality correction unavailable | error=%s",
                    type(exc).__name__,
                )

        stage_timings["quality_correction_ms"] = round(
            (time.perf_counter() - stage_start) * 1000,
            2,
        )

        # --------------------------------------------
        # STAGE 7: FINAL QUALITY REVALIDATION
        # --------------------------------------------

        stage_start = time.perf_counter()

        final_quality_report = quality_report

        if (
            correction_report is not None
            and correction_report.get("applied", False)
        ):

            try:

                final_quality_report = (
                    hybrid_quality_validator.validate_questions(
                        questions=questions,
                        candidate_context=request.candidate_context,
                        configuration=request.configuration,
                    )
                )

                providers_used.update(
                    final_quality_report.get(
                        "providers_used", []
                    )
                )

                quality_tokens += final_quality_report.get(
                    "reported_total_tokens", 0
                )

                # Identify questions actually changed by correction.

                changed_indices = [
                    index
                    for index, question in enumerate(questions)
                    if question.model_dump(mode="json")
                    != before_correction[index].model_dump(mode="json")
                ]

                assessments = final_quality_report.get(
                    "question_results", []
                )

                invalid_corrections = []

                for index in changed_indices:

                    matches = [
                        item for item in assessments
                        if item.get("question_index") == index
                    ]

                    if len(matches) != 1:

                        invalid_corrections.append(index)
                        continue

                    assessment = matches[0]

                    acceptable_verdicts = (
                        {"appears_correct"}
                        if preferences.include_reference_answers
                        else {"appears_correct", "not_assessed"}
                    )

                    score = assessment.get("quality_score")

                    if (
                        assessment.get("question")
                        != questions[index].question

                        or assessment.get("confidence")
                        not in {"medium", "high"}

                        or assessment.get("status")
                        not in {
                            "quality_screening_passed",
                            "review_required",
                        }

                        or assessment.get("missing_validation_layers")

                        or assessment.get("technical_verdict")
                        not in acceptable_verdicts

                        or type(score) not in (int, float)

                        or not (
                            hybrid_quality_validator.PASS_THRESHOLD
                            <= score <= 100
                        )

                        or any(
                            not issue.get("advisory_only", False)
                            for issue in assessment.get("issues", [])
                        )
                    ):

                        invalid_corrections.append(index)

                if invalid_corrections:

                    final_quality_report[
                        "validation_completed"
                    ] = False

                    warnings.append(
                        "Corrected questions failed final "
                        "acceptance checks at indices: "
                        + str(invalid_corrections)
                    )


                warnings.extend(
                    final_quality_report.get("warnings", [])
                )

                if (
                    not final_quality_report.get("success", False)
                    or not final_quality_report.get(
                        "validation_completed", False
                    )
                    or final_quality_report.get(
                        "critical_review_count", 0
                    )
                    or set(final_quality_report.get(
                        "providers_used", []
                    )) != {"gemini"}
                ):

                    questions = before_correction

                    correction_report["applied"] = False

                    correction_report["rollback_reason"] = (
                        "Final quality revalidation unsuccessful."
                    )

                    final_quality_report = quality_report

                    warnings.append(
                        "Corrections rolled back after "
                        "final quality revalidation."
                    )

            except Exception as exc:

                questions = before_correction

                correction_report["applied"] = False

                correction_report["rollback_reason"] = (
                    type(exc).__name__
                )

                final_quality_report = quality_report

                warnings.append(
                    "Final quality revalidation unavailable; "
                    "original questions retained."
                )

        stage_timings["final_quality_validation_ms"] = round(
            (time.perf_counter() - stage_start) * 1000,
            2,
        )

        # Refresh reports against the actual final questions.

        duplicate_report = (
            duplicate_detector.analyze_questions(
                questions
            )
        )

        warnings.extend(
            duplicate_report.get("warnings", [])
        )

        final_coverage = (
            reference_answer_generator.get_coverage(
                questions
            )
        )


        # --------------------------------------------
        # STAGE 8: FINAL INTEGRITY VALIDATION
        # --------------------------------------------

        stage_start = time.perf_counter()

        errors.extend(
            self.validate_final_questions(
                request=request,
                questions=questions,
                original_questions=original_questions,
            )
        )

        difficulty_distribution = (
            difficulty_manager.count_questions(
                questions
            )
        )

        ai_question_count = sum(
            question.source == "ai"
            for question in questions
        )

        manual_question_count = (
            len(questions) - ai_question_count
        )

        semantic_review_required = (
            duplicate_report["review_required"]
            or duplicate_report["regeneration_required"]
            or not duplicate_report[
                "semantic_analysis_available"
            ]
        )

        reference_review_required = (
            preferences.include_reference_answers
            and final_coverage[
                "questions_without_reference_answers"
            ] > 0
        )

        success = not errors

        stage_timings["final_validation_ms"] = round(
            (time.perf_counter() - stage_start) * 1000,
            2,
        )

        processing_time = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        # --------------------------------------------
        # STAGE 6: STRUCTURED BACKEND RESPONSE
        # --------------------------------------------

        result = {
            "success": success,
            "status": (
                "validation_failed"
                if not success
                else "review_required"
                if (
                    semantic_review_required
                    or reference_review_required
                    or quality_review_required
                )
                else "completed"
            ),
            "approval_status": (
                "pending_approval"
                if success
                else "draft"
            ),
            "total_questions": len(questions),
            "expected_questions":
                request.configuration.total_questions,
            "ai_question_count": ai_question_count,
            "manual_question_count": manual_question_count,
            "difficulty_distribution":
                difficulty_distribution,
            "estimated_duration_minutes": sum(
                question.estimated_time_minutes
                for question in questions
            ),
            "language": preferences.language,
            "generation_mode":
                request.configuration.generation_mode,
            "questions": [
                question.model_dump()
                for question in questions
            ],
            "duplicate_analysis": {
                "initial_summary":
                    initial_duplicate_summary,
                "final_report":
                    duplicate_report,
            },
            "regeneration": {
                "enabled":
                    auto_regenerate_duplicates,
                "attempted_operations":
                    regeneration_attempts,
                "successful_regenerations":
                    regeneration_count,
                "history":
                    regeneration_history,
            },
            "reference_answers": {
                "initial_coverage":
                    initial_coverage,
                "final_coverage":
                    final_coverage,
            },
            "semantic_review_required":
                semantic_review_required,
            "reference_review_required":
                reference_review_required,
            "recruiter_approval_required": True,

            "quality_review_required":
                quality_review_required,

            "quality_validation": {
                "enabled": enable_quality_validation,
                "initial_report": quality_report,
                "final_report": final_quality_report,
                "technical_accuracy_verified": False,
            },

            "quality_correction": {
                "enabled": auto_correct_questions,
                "maximum_corrections":
                    self.max_quality_corrections,
                "report": correction_report,
            },

            "quality_validation_tokens":
                quality_tokens,

            "quality_correction_tokens":
                correction_tokens,

            "reported_pipeline_tokens": (
                total_tokens
                + quality_tokens
                + correction_tokens
            ),
            "providers_used": sorted(providers_used),
            "generation_and_regeneration_tokens":
                total_tokens,
            "stage_timings": stage_timings,
            "processing_time_ms": processing_time,
            "warnings": list(dict.fromkeys(warnings)),
            "errors": errors,
        }

        logger.info(
            "Interview pipeline completed "
            "| success=%s | status=%s "
            "| total=%s | regenerations=%s "
            "| latency_ms=%s",
            success,
            result["status"],
            len(questions),
            regeneration_count,
            processing_time,
        )

        return result


# Shared singleton instance
interview_pipeline = InterviewPipeline()