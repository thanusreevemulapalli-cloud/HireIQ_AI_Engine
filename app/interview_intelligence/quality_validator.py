
"""
HireIQ AI Engine
Interview Question Quality Validator

Stage 1:
Deterministic quality screening.

This module identifies potential quality issues without
making external AI provider requests.
"""

import re
import time
from typing import Any

from app.schemas.interview import InterviewQuestion


class QuestionQualityValidator:

    QUALITY_WEIGHTS = {
        "relevance": 20,
        "technical_accuracy": 25,
        "difficulty_alignment": 15,
        "domain_alignment": 10,
        "clarity": 15,
        "time_feasibility": 10,
        "fairness": 5,
    }

    PASS_THRESHOLD = 85.0
    REVIEW_THRESHOLD = 70.0

    DIFFICULTY_LIMITS = {
        "easy": {
            "recommended_words": 60,
            "recommended_tasks": 2,
            "recommended_minutes": 2,
        },
        "medium": {
            "recommended_words": 120,
            "recommended_tasks": 3,
            "recommended_minutes": 4,
        },
        "hard": {
            "recommended_words": 220,
            "recommended_tasks": 5,
            "recommended_minutes": 6,
        },
    }

    TASK_PATTERN = re.compile(
        r"\b("
        r"explain|describe|identify|implement|"
        r"compare|demonstrate|design|develop|"
        r"write|evaluate|analyze|analyse|"
        r"debug|optimize|optimise|justify|"
        r"propose|calculate|derive|solve"
        r")\b",
        re.IGNORECASE,
    )

    CONTEXT_PATTERNS = [
        r"\bthe following code\b",
        r"\bthe following script\b",
        r"\bthe following dataset\b",
        r"\bthe code below\b",
        r"\bthe given code\b",
        r"\bthe provided script\b",
        r"\bthe above code\b",
        r"\bissues in the code\b",
        r"\berrors in the script\b",
    ]

    FAIRNESS_PATTERNS = [
        r"\bwhat is your religion\b",
        r"\bwhat is your caste\b",
        r"\bare you married\b",
        r"\bare you pregnant\b",
        r"\bdo you plan to have children\b",
        r"\bwhat is your sexual orientation\b",
        r"\bwhat is your political affiliation\b",
    ]

    GUARANTEE_PATTERNS = [
        r"\bguarantees?\b",
        r"\balways improves?\b",
        r"\b100\s*%\s+accurate\b",
        r"\bwill definitely\b",
        r"\bnever fails?\b",
    ]

    def _enum_value(self, value: Any) -> str:

        return str(getattr(value, "value", value))

    def _create_issue(
        self,
        code: str,
        severity: str,
        dimension: str,
        message: str,
        recommendation: str,
    ) -> dict:

        return {
            "code": code,
            "severity": severity,
            "dimension": dimension,
            "message": message,
            "recommendation": recommendation,
        }

    # ======================================================
    # QUESTION CLARITY
    # ======================================================

    def _check_clarity(
        self,
        question: InterviewQuestion,
    ) -> list[dict]:

        issues = []

        text = question.question.strip()

        if len(text) < 10:

            issues.append(
                self._create_issue(
                    code="QUESTION_TOO_SHORT",
                    severity="medium",
                    dimension="clarity",
                    message=(
                        "The question may lack sufficient context."
                    ),
                    recommendation=(
                        "Provide a clear and complete interview question."
                    ),
                )
            )

        references_external_context = any(
            re.search(pattern, text, re.IGNORECASE)
            for pattern in self.CONTEXT_PATTERNS
        )

        contains_code_block = bool(
            re.search(
                r"```[\s\S]+?```",
                text,
            )
        )

        if (
            references_external_context
            and not contains_code_block
        ):

            issues.append(
                self._create_issue(
                    code="POSSIBLE_MISSING_CONTEXT",
                    severity="high",
                    dimension="clarity",
                    message=(
                        "The question refers to code, a script, "
                        "or a dataset that may not be supplied."
                    ),
                    recommendation=(
                        "Include the required material or rewrite "
                        "the question as a self-contained scenario."
                    ),
                )
            )

        return issues

    # ======================================================
    # DIFFICULTY ALIGNMENT
    # ======================================================

    def _check_difficulty(
        self,
        question: InterviewQuestion,
    ) -> list[dict]:

        issues = []

        difficulty = self._enum_value(
            question.difficulty
        )

        limits = self.DIFFICULTY_LIMITS.get(
            difficulty,
            self.DIFFICULTY_LIMITS["medium"],
        )

        word_count = len(
            question.question.split()
        )

        task_count = len(
            self.TASK_PATTERN.findall(
                question.question
            )
        )

        if word_count > limits["recommended_words"]:

            issues.append(
                self._create_issue(
                    code="QUESTION_LENGTH_HIGH",
                    severity="low",
                    dimension="difficulty_alignment",
                    message=(
                        f"Question contains {word_count} words, "
                        f"above the suggested {difficulty} "
                        "question length."
                    ),
                    recommendation=(
                        "Review the question length and simplify "
                        "unnecessary instructions."
                    ),
                )
            )

        if task_count > limits["recommended_tasks"]:

            issues.append(
                self._create_issue(
                    code="POSSIBLE_TASK_OVERLOAD",
                    severity="medium",
                    dimension="difficulty_alignment",
                    message=(
                        f"Detected {task_count} possible task verbs "
                        f"in a {difficulty} question."
                    ),
                    recommendation=(
                        "Reduce the number of independent tasks "
                        "or reconsider the difficulty level."
                    ),
                )
            )

        return issues

    # ======================================================
    # TIME FEASIBILITY
    # ======================================================

    def _check_time_feasibility(
        self,
        question: InterviewQuestion,
    ) -> list[dict]:

        issues = []

        difficulty = self._enum_value(
            question.difficulty
        )

        limits = self.DIFFICULTY_LIMITS.get(
            difficulty,
            self.DIFFICULTY_LIMITS["medium"],
        )

        task_count = len(
            self.TASK_PATTERN.findall(
                question.question
            )
        )

        allocated_time = (
            question.estimated_time_minutes
        )

        if (
            task_count > limits["recommended_tasks"]
            and allocated_time
            <= limits["recommended_minutes"]
        ):

            issues.append(
                self._create_issue(
                    code="POSSIBLE_TIME_MISMATCH",
                    severity="medium",
                    dimension="time_feasibility",
                    message=(
                        "The number of requested tasks may exceed "
                        f"the allocated {allocated_time} minutes."
                    ),
                    recommendation=(
                        "Simplify the question or review "
                        "the estimated response duration."
                    ),
                )
            )

        return issues

    # ======================================================
    # REFERENCE ANSWER SCREENING
    # ======================================================

    def _check_reference_answer(
        self,
        question: InterviewQuestion,
        require_reference_answer: bool,
    ) -> list[dict]:

        issues = []

        answer = (
            question.reference_answer or ""
        ).strip()

        if not answer:

            if require_reference_answer:

                issues.append(
                    self._create_issue(
                        code="MISSING_REFERENCE_ANSWER",
                        severity="high",
                        dimension="technical_accuracy",
                        message=(
                            "A required reference answer is missing."
                        ),
                        recommendation=(
                            "Generate a reference answer "
                            "before recruiter approval."
                        ),
                    )
                )

            return issues

        if any(
            re.search(pattern, answer, re.IGNORECASE)
            for pattern in self.GUARANTEE_PATTERNS
        ):

            issues.append(
                self._create_issue(
                    code="POSSIBLE_UNSUPPORTED_CLAIM",
                    severity="medium",
                    dimension="technical_accuracy",
                    message=(
                        "The reference answer contains an "
                        "absolute or potentially unsupported claim."
                    ),
                    recommendation=(
                        "Verify the claim using technical "
                        "knowledge or authoritative documentation."
                    ),
                )
            )

        if not question.evaluation_criteria:

            issues.append(
                self._create_issue(
                    code="MISSING_EVALUATION_CRITERIA",
                    severity="medium",
                    dimension="clarity",
                    message=(
                        "No evaluation criteria are available."
                    ),
                    recommendation=(
                        "Define the key concepts expected "
                        "in a correct candidate response."
                    ),
                )
            )

        return issues

    # ======================================================
    # FAIRNESS SCREENING
    # ======================================================

    def _check_fairness(
        self,
        question: InterviewQuestion,
    ) -> list[dict]:

        issues = []

        if any(
            re.search(
                pattern,
                question.question,
                re.IGNORECASE,
            )
            for pattern in self.FAIRNESS_PATTERNS
        ):

            issues.append(
                self._create_issue(
                    code="POTENTIALLY_DISCRIMINATORY_QUESTION",
                    severity="critical",
                    dimension="fairness",
                    message=(
                        "The question appears to request "
                        "sensitive personal information."
                    ),
                    recommendation=(
                        "Remove or replace the question "
                        "with a job-related assessment."
                    ),
                )
            )

        return issues

    # ======================================================
    # INDIVIDUAL QUESTION VALIDATION
    # ======================================================

    def validate_question(
        self,
        question: InterviewQuestion,
        require_reference_answer: bool = True,
    ) -> dict:

        issues = []

        issues.extend(
            self._check_clarity(question)
        )

        issues.extend(
            self._check_difficulty(question)
        )

        issues.extend(
            self._check_time_feasibility(question)
        )

        issues.extend(
            self._check_reference_answer(
                question,
                require_reference_answer,
            )
        )

        issues.extend(
            self._check_fairness(question)
        )

        critical_count = sum(
            issue["severity"] == "critical"
            for issue in issues
        )

        high_count = sum(
            issue["severity"] == "high"
            for issue in issues
        )

        source = self._enum_value(
            question.source
        )

        protected = (
            question.mandatory
            or source != "ai"
        )

        if critical_count:

            status = "critical_review_required"

        elif high_count:

            status = "review_required"

        elif issues:

            status = "flagged"

        else:

            status = "screening_passed"

        return {
            "question": question.question,
            "domain": question.domain,
            "difficulty": self._enum_value(
                question.difficulty
            ),
            "source": source,
            "protected": protected,
            "status": status,
            "word_count": len(
                question.question.split()
            ),
            "estimated_task_count": len(
                self.TASK_PATTERN.findall(
                    question.question
                )
            ),
            "estimated_time_minutes": (
                question.estimated_time_minutes
            ),
            "issue_count": len(issues),
            "critical_issue_count": critical_count,
            "high_issue_count": high_count,
            "review_required": bool(issues),
            "regeneration_candidate": (
                not protected
                and bool(critical_count or high_count)
            ),
            "quality_score": None,
            "technical_accuracy_verified": False,
            "issues": issues,
        }

    # ======================================================
    # COMPLETE INTERVIEW QUALITY SCREENING
    # ======================================================

    def validate_questions(
        self,
        questions: list[InterviewQuestion],
        require_reference_answers: bool = True,
    ) -> dict:

        if not 1 <= len(questions) <= 50:

            raise ValueError(
                "Question count must be between 1 and 50."
            )

        start_time = time.perf_counter()

        results = []

        for index, question in enumerate(questions):

            result = self.validate_question(
                question=question,
                require_reference_answer=(
                    require_reference_answers
                ),
            )

            result["question_index"] = index

            results.append(result)

        flagged_indices = [
            result["question_index"]
            for result in results
            if result["review_required"]
        ]

        regeneration_indices = [
            result["question_index"]
            for result in results
            if result["regeneration_candidate"]
        ]

        critical_count = sum(
            result["critical_issue_count"]
            for result in results
        )

        high_count = sum(
            result["high_issue_count"]
            for result in results
        )

        passed_count = sum(
            result["status"] == "screening_passed"
            for result in results
        )

        return {
            "success": True,
            "validation_type": "deterministic_screening",
            "status": (
                "review_required"
                if flagged_indices
                else "screening_passed"
            ),
            "total_questions": len(questions),
            "passed_questions": passed_count,
            "flagged_questions": len(flagged_indices),
            "total_issues": sum(
                result["issue_count"]
                for result in results
            ),
            "critical_issue_count": critical_count,
            "high_issue_count": high_count,
            "screening_pass_rate": round(
                passed_count / len(questions) * 100,
                2,
            ),
            "flagged_indices": flagged_indices,
            "regeneration_indices": regeneration_indices,
            "review_required": bool(flagged_indices),
            "overall_quality_score": None,
            "semantic_validation_completed": False,
            "technical_validation_completed": False,
            "quality_weights": self.QUALITY_WEIGHTS.copy(),
            "processing_time_ms": round(
                (time.perf_counter() - start_time) * 1000,
                2,
            ),
            "question_results": results,
        }


# Shared singleton

quality_validator = QuestionQualityValidator()
