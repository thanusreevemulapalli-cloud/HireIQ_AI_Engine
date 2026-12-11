import hashlib
import json

from datetime import datetime, timezone

from app.schemas.interview import (
    InterviewQuestion,
    QuestionGenerationRequest,
)

from app.interview_intelligence.duplicate_detector import (
    duplicate_detector,
)

from app.interview_intelligence.reference_answers import (
    reference_answer_generator,
)

from app.utils.logger import logger


class ApprovalManager:

    def __init__(self):

        self.valid_statuses = {
            "draft",
            "pending_approval",
            "approved",
            "locked",
        }

        self.allowed_transitions = {
            "draft": {"pending_approval"},
            "pending_approval": {"draft", "approved"},
            "approved": {"pending_approval", "locked"},
            "locked": set(),
        }

    @staticmethod
    def get_timestamp() -> str:

        return datetime.now(timezone.utc).isoformat()

    def validate_status(self, status: str) -> None:

        if status not in self.valid_statuses:

            raise ValueError(
                f"Invalid interview status: {status}"
            )

    def can_modify(self, status: str) -> bool:

        self.validate_status(status)

        return status in {
            "draft",
            "pending_approval",
        }

    def can_start(self, status: str) -> bool:

        self.validate_status(status)

        return status == "approved"

    def validate_transition(
        self,
        current_status: str,
        new_status: str,
    ) -> None:

        self.validate_status(current_status)
        self.validate_status(new_status)

        if new_status not in (
            self.allowed_transitions[current_status]
        ):

            raise ValueError(
                f"Invalid status transition: "
                f"{current_status} -> {new_status}"
            )

    # --------------------------------------------
    # QUESTION INTEGRITY
    # --------------------------------------------

    def generate_question_hash(
        self,
        questions: list[InterviewQuestion],
    ) -> str:

        question_data = [
            question.model_dump(mode="json")
            for question in questions
        ]

        serialized_data = json.dumps(
            question_data,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        )

        return hashlib.sha256(
            serialized_data.encode("utf-8")
        ).hexdigest()

    def generate_configuration_hash(
        self,
        request: QuestionGenerationRequest,
    ) -> str:

        serialized_data = json.dumps(
            request.model_dump(mode="json"),
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        )

        return hashlib.sha256(
            serialized_data.encode("utf-8")
        ).hexdigest()

    def verify_question_integrity(
        self,
        questions: list[InterviewQuestion],
        approved_question_hash: str,
    ) -> bool:

        current_hash = self.generate_question_hash(
            questions
        )

        return current_hash == approved_question_hash

    # --------------------------------------------
    # APPROVAL READINESS
    # --------------------------------------------

    def check_approval_readiness(
        self,
        request: QuestionGenerationRequest,
        questions: list[InterviewQuestion],
    ) -> dict:

        errors = []
        warnings = []

        configuration = request.configuration
        preferences = configuration.preferences

        # Validate total question count

        if len(questions) != configuration.total_questions:

            errors.append(
                "Question count does not match configuration"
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

        # Validate domains and difficulty

        valid_domains = {
            domain.domain_name
            for domain in configuration.domains
        }

        for question in questions:

            if question.source == "ai":

                if question.domain not in valid_domains:

                    errors.append(
                        "AI question has an invalid domain"
                    )

                if question.mandatory:

                    errors.append(
                        "AI question cannot be marked mandatory"
                    )

                for topic in preferences.excluded_topics:

                    if (
                        topic.strip()
                        and topic.casefold()
                        in question.question.casefold()
                    ):

                        errors.append(
                            "AI question contains an excluded topic"
                        )

        for domain in configuration.domains:

            domain_questions = [
                question
                for question in questions
                if question.domain == domain.domain_name
            ]

            if len(domain_questions) != domain.total_questions:

                errors.append(
                    f"Invalid question count for "
                    f"domain: {domain.domain_name}"
                )

            actual_distribution = {
                "easy": 0,
                "medium": 0,
                "hard": 0,
            }

            for question in domain_questions:

                actual_distribution[
                    question.difficulty
                ] += 1

            if domain.difficulty_distribution is not None:

                expected_distribution = (
                    domain.difficulty_distribution.model_dump()
                )

                if domain.difficulty_mode == "manual":

                    if (
                        actual_distribution
                        != expected_distribution
                    ):

                        errors.append(
                            f"Difficulty distribution mismatch "
                            f"for domain: {domain.domain_name}"
                        )

                elif domain.difficulty_mode == "hybrid":

                    for level in (
                        "easy",
                        "medium",
                        "hard",
                    ):

                        if (
                            actual_distribution[level]
                            < expected_distribution[level]
                        ):

                            errors.append(
                                f"Minimum difficulty requirement "
                                f"not satisfied for "
                                f"{domain.domain_name}: {level}"
                            )

            # Verify mandatory domain questions

            for mandatory_question in domain.mandatory_questions:

                matching_questions = [
                    question
                    for question in domain_questions
                    if (
                        question.question
                        == mandatory_question.question
                        and question.source
                        == "recruiter_domain"
                        and question.mandatory
                        and question.difficulty
                        == mandatory_question.difficulty
                        and question.category
                        == mandatory_question.category
                    )
                ]

                if len(matching_questions) != 1:

                    errors.append(
                        f"Mandatory question missing, modified "
                        f"or duplicated in domain: "
                        f"{domain.domain_name}"
                    )

        # Validate personalised questions

        selected_personalised = [
            question
            for question in configuration.personalised_questions
            if question.include_in_interview
        ]

        actual_personalised = [
            question
            for question in questions
            if question.source == "recruiter_personalised"
        ]

        if len(actual_personalised) != len(selected_personalised):

            errors.append(
                "Personalised question count mismatch"
            )

        for selected in selected_personalised:

            matching_questions = [
                question
                for question in actual_personalised
                if (
                    question.question == selected.question
                    and question.difficulty == selected.difficulty
                    and question.category == selected.category
                    and question.mandatory == selected.required
                    and question.domain is None
                )
            ]

            if len(matching_questions) != 1:

                errors.append(
                    "Personalised question missing, modified "
                    "or duplicated"
                )

        # Reject structurally invalid interviews before
        # performing expensive embedding inference.

        if errors:

            return {
                "ready_for_approval": False,
                "requires_review": False,
                "errors": list(dict.fromkeys(errors)),
                "warnings": [],
                "duplicate_summary": None,
                "reference_answer_coverage": None,
                "question_hash":
                    self.generate_question_hash(questions),
                "configuration_hash":
                    self.generate_configuration_hash(request),
            }

        # Duplicate analysis

        duplicate_report = (
            duplicate_detector.analyze_questions(
                questions
            )
        )

        warnings.extend(
            duplicate_report["warnings"]
        )

        if duplicate_report["regeneration_required"]:

            errors.append(
                "Unresolved exact AI duplicates must be replaced"
            )

        if duplicate_report["review_required"]:

            warnings.append(
                "Question overlap requires recruiter review"
            )

        if not duplicate_report[
            "semantic_analysis_available"
        ]:

            warnings.append(
                "Semantic duplicate analysis unavailable"
            )

        # Reference answer coverage

        coverage = reference_answer_generator.get_coverage(
            questions
        )

        if preferences.include_reference_answers:

            if coverage[
                "questions_without_reference_answers"
            ] > 0:

                errors.append(
                    "Required reference answers are missing"
                )

            if any(
                not question.evaluation_criteria
                for question in questions
            ):

                warnings.append(
                    "Some questions have no evaluation criteria"
                )

        return {
            "ready_for_approval": not errors,
            "requires_review": bool(warnings),
            "errors": list(dict.fromkeys(errors)),
            "warnings": list(dict.fromkeys(warnings)),
            "duplicate_summary": {
                "exact_duplicate_count":
                    duplicate_report["exact_duplicate_count"],
                "potential_duplicate_count":
                    duplicate_report["potential_duplicate_count"],
                "high_overlap_count":
                    duplicate_report["high_overlap_count"],
                "semantic_analysis_available":
                    duplicate_report[
                        "semantic_analysis_available"
                    ],
            },
            "reference_answer_coverage": coverage,
            "question_hash":
                self.generate_question_hash(questions),
            "configuration_hash":
                self.generate_configuration_hash(request),
        }

    # --------------------------------------------
    # SUBMIT FOR APPROVAL
    # --------------------------------------------

    def submit_for_approval(
        self,
        request: QuestionGenerationRequest,
        questions: list[InterviewQuestion],
        current_status: str,
    ) -> dict:

        self.validate_transition(
            current_status,
            "pending_approval",
        )

        readiness = self.check_approval_readiness(
            request,
            questions,
        )

        if not readiness["ready_for_approval"]:

            return {
                "success": False,
                "previous_status": current_status,
                "approval_status": current_status,
                "readiness": readiness,
            }

        return {
            "success": True,
            "previous_status": current_status,
            "approval_status": "pending_approval",
            "submitted_at": self.get_timestamp(),
            "readiness": readiness,
        }

    # --------------------------------------------
    # APPROVE INTERVIEW
    # --------------------------------------------

    def approve_interview(
        self,
        request: QuestionGenerationRequest,
        questions: list[InterviewQuestion],
        current_status: str,
        recruiter_id: str,
        expected_question_hash: str,
        expected_configuration_hash: str,
        acknowledge_warnings: bool = False,
    ) -> dict:

        self.validate_transition(
            current_status,
            "approved",
        )

        if (
            not isinstance(recruiter_id, str)
            or not recruiter_id.strip()
        ):

            raise ValueError("Recruiter ID is required")

        if not self.verify_question_integrity(
            questions,
            expected_question_hash,
        ):

            raise ValueError(
                "Questions changed after recruiter review"
            )

        if (
            self.generate_configuration_hash(request)
            != expected_configuration_hash
        ):

            raise ValueError(
                "Configuration changed after recruiter review"
            )

        readiness = self.check_approval_readiness(
            request,
            questions,
        )

        if not readiness["ready_for_approval"]:

            return {
                "success": False,
                "approval_status": current_status,
                "message": "Interview validation failed",
                "readiness": readiness,
            }

        if (
            readiness["requires_review"]
            and not acknowledge_warnings
        ):

            return {
                "success": False,
                "approval_status": current_status,
                "message": (
                    "Recruiter must review and "
                    "acknowledge warnings"
                ),
                "readiness": readiness,
            }

        logger.info("Interview approval validated")

        return {
            "success": True,
            "previous_status": current_status,
            "approval_status": "approved",
            "approved_by": recruiter_id,
            "approved_at": self.get_timestamp(),
            "approved_question_hash":
                readiness["question_hash"],
            "approved_configuration_hash":
                readiness["configuration_hash"],
            "total_questions": len(questions),
            "warnings_acknowledged":
                acknowledge_warnings,
            "warnings": readiness["warnings"],
        }

    # --------------------------------------------
    # REOPEN APPROVED INTERVIEW
    # --------------------------------------------

    def reopen_interview(
        self,
        current_status: str,
        recruiter_id: str,
        reason: str,
    ) -> dict:

        if current_status != "approved":

            raise ValueError(
                "Only approved interviews can be reopened"
            )

        self.validate_transition(
            current_status,
            "pending_approval",
        )

        if (
            not isinstance(recruiter_id, str)
            or not recruiter_id.strip()
        ):

            raise ValueError("Recruiter ID is required")

        if (
            not isinstance(reason, str)
            or not reason.strip()
        ):

            raise ValueError("Reopening reason is required")

        logger.info("Interview reopening validated")

        return {
            "success": True,
            "previous_status": current_status,
            "approval_status": "pending_approval",
            "reopened_by": recruiter_id,
            "reopened_at": self.get_timestamp(),
            "reason": reason,
            "approved_by": None,
            "approved_at": None,
            "approved_question_hash": None,
            "approved_configuration_hash": None,
            "requires_new_approval": True,
        }

    # --------------------------------------------
    # LOCK INTERVIEW
    # --------------------------------------------

    def lock_interview(
        self,
        request: QuestionGenerationRequest,
        questions: list[InterviewQuestion],
        current_status: str,
        approved_question_hash: str,
        approved_configuration_hash: str,
    ) -> dict:

        self.validate_transition(
            current_status,
            "locked",
        )

        if not self.verify_question_integrity(
            questions,
            approved_question_hash,
        ):

            raise ValueError(
                "Interview questions changed after approval"
            )

        if (
            self.generate_configuration_hash(request)
            != approved_configuration_hash
        ):

            raise ValueError(
                "Interview configuration changed after approval"
            )

        logger.info("Interview locking validated")

        return {
            "success": True,
            "previous_status": current_status,
            "approval_status": "locked",
            "locked_at": self.get_timestamp(),
            "question_hash": approved_question_hash,
            "configuration_hash":
                approved_configuration_hash,
            "total_questions": len(questions),
            "modification_allowed": False,
        }

    # --------------------------------------------
    # CANDIDATE-SAFE QUESTION RESPONSE
    # --------------------------------------------

    def get_candidate_question(
        self,
        questions: list[InterviewQuestion],
        question_index: int,
        current_status: str,
        approved_question_hash: str,
    ) -> dict:

        if current_status != "locked":

            raise ValueError(
                "Interview must be locked before "
                "questions are delivered"
            )

        if not self.verify_question_integrity(
            questions,
            approved_question_hash,
        ):

            raise ValueError(
                "Interview question integrity check failed"
            )

        if (
            type(question_index) is not int
            or question_index < 0
            or question_index >= len(questions)
        ):

            raise ValueError("Invalid question index")

        question = questions[question_index]

        # Explicit allowlist prevents internal evaluation
        # fields from appearing in candidate responses.

        return {
            "question_number": question_index + 1,
            "total_questions": len(questions),
            "question": question.question,
            "estimated_time_minutes":
                question.estimated_time_minutes,
        }

    # --------------------------------------------
    # BACKEND PERMISSIONS SUMMARY
    # --------------------------------------------

    def get_permissions(
        self,
        status: str,
    ) -> dict:

        self.validate_status(status)

        return {
            "approval_status": status,
            "can_edit": self.can_modify(status),
            "can_regenerate": self.can_modify(status),
            "can_add_questions": self.can_modify(status),
            "can_remove_questions": self.can_modify(status),
            "can_reorder_questions": self.can_modify(status),
            "can_submit_for_approval": status == "draft",
            "can_approve": status == "pending_approval",
            "can_reopen": status == "approved",
            "can_start": self.can_start(status),
            "is_locked": status == "locked",
        }


# Shared singleton instance
approval_manager = ApprovalManager()