
"""
HireIQ AI Engine
Hybrid Question Quality Validator

Combines deterministic screening, semantic relevance
and LLM-based technical quality assessment.

Does not modify interview questions or manage
recruiter approval and backend state.
"""

import time
import math

from typing import Any

from app.schemas.interview import (
    InterviewQuestion,
    CandidateContext,
    InterviewConfiguration,
)

from app.interview_intelligence.quality_validator import (
    quality_validator,
)

from app.interview_intelligence.semantic_validator import (
    semantic_validator,
)

from app.interview_intelligence.technical_validator import (
    technical_validator,
)


class HybridQualityValidator:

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

    SEVERITY_ORDER = {
        "low": 1,
        "medium": 2,
        "high": 3,
        "critical": 4,
    }

    # ======================================================
    # HELPER METHODS
    # ======================================================

    def _enum_value(self, value: Any) -> str:

        return str(
            getattr(value, "value", value)
        )

    def _is_protected(
        self,
        question: InterviewQuestion,
    ) -> bool:

        return (
            question.mandatory
            or self._enum_value(question.source) != "ai"
        )

    def _index_results(
        self,
        report: dict,
    ) -> dict:

        return {
            item["question_index"]: item
            for item in report.get(
                "question_results", []
            )
        }

    # ======================================================
    # SAFE VALIDATOR EXECUTION
    # ======================================================

    def _run_validator(
        self,
        name: str,
        function,
        **kwargs,
    ) -> dict:

        start_time = time.perf_counter()

        try:

            report = function(**kwargs)

            if not isinstance(report, dict):

                raise TypeError(
                    "Invalid validator response"
                )

            return report

        except Exception as exc:

            return {
                "success": False,
                "status": "degraded",
                "question_results": [],
                "review_required": True,
                "warnings": [
                    f"{name} unavailable: "
                    f"{type(exc).__name__}"
                ],
                "processing_time_ms": round(
                    (
                        time.perf_counter()
                        - start_time
                    ) * 1000,
                    2,
                ),
            }

    # ======================================================
    # INDEPENDENT SCORE CALCULATION
    # ======================================================

    def _calculate_quality_score(
        self,
        scores: dict,
    ) -> float | None:

        weighted_sum = 0.0

        available_weight = 0.0

        for dimension, weight in (
            self.QUALITY_WEIGHTS.items()
        ):

            if dimension not in scores:

                return None

            value = scores[dimension]

            if value is None:

                if dimension == "technical_accuracy":

                    continue

                return None

            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0 <= value <= 100
            ):

                return None

            weighted_sum += value * weight

            available_weight += weight

        if available_weight <= 0:

            return None

        return round(
            weighted_sum / available_weight,
            2,
        )

    # ======================================================
    # ISSUE NORMALIZATION
    # ======================================================

    def _normalize_issues(
        self,
        issues: list,
        source: str,
    ) -> list[dict]:

        normalized = []

        for issue in issues:

            severity = issue.get(
                "severity", "medium"
            )

            if severity not in self.SEVERITY_ORDER:

                severity = "medium"

            normalized.append({
                "source": source,
                "code": issue.get(
                    "code",
                    f"{source.upper()}_ISSUE",
                ),
                "dimension": issue.get(
                    "dimension",
                    "relevance"
                    if source == "semantic"
                    else "general",
                ),
                "severity": severity,
                "description": issue.get(
                    "description",
                    issue.get("message", ""),
                ),
                "recommendation": issue.get(
                    "recommendation",
                    "Review the reported issue.",
                ),
                "advisory_only": (
                    source == "semantic"
                ),
            })

        return normalized

    def _create_issue(
        self,
        code: str,
        dimension: str,
        severity: str,
        description: str,
        recommendation: str,
        advisory_only: bool = False,
    ) -> dict:

        return {
            "source": "hybrid",
            "code": code,
            "dimension": dimension,
            "severity": severity,
            "description": description,
            "recommendation": recommendation,
            "advisory_only": advisory_only,
        }

    # ======================================================
    # CONFLICT DETECTION
    # ======================================================

    def _detect_conflicts(
        self,
        deterministic: dict | None,
        semantic: dict | None,
        technical: dict | None,
    ) -> list[dict]:

        conflicts = []

        if semantic and technical:

            technical_scores = technical.get(
                "scores", {}
            )

            relevance = technical_scores.get(
                "relevance"
            )

            if (
                semantic.get("classification") == "weak"
                and isinstance(relevance, (int, float))
                and relevance >= 85
            ):

                conflicts.append({
                    "code": "SEMANTIC_LLM_CONFLICT",
                    "dimension": "relevance",
                    "description": (
                        "Semantic similarity is weak, "
                        "but the LLM considers the "
                        "question highly relevant."
                    ),
                    "resolution": (
                        "Retain both signals and request "
                        "contextual review. Do not "
                        "regenerate based on similarity "
                        "alone."
                    ),
                })

        if deterministic and technical:

            if (
                deterministic.get(
                    "high_issue_count", 0
                ) > 0
                and technical.get("status")
                == "assessment_passed"
            ):

                conflicts.append({
                    "code": "STRUCTURAL_LLM_CONFLICT",
                    "dimension": "clarity",
                    "description": (
                        "Deterministic screening found "
                        "a high-severity issue that "
                        "the LLM assessment did not flag."
                    ),
                    "resolution": (
                        "Preserve the deterministic "
                        "warning and require correction "
                        "or manual confirmation."
                    ),
                })

        return conflicts

    # ======================================================
    # SCORING CONSISTENCY CHECK
    # ======================================================

    def _check_score_consistency(
        self,
        technical: dict,
        recalculated_score: float | None,
    ) -> list[dict]:

        issues = []

        reported_score = technical.get(
            "quality_score"
        )

        if recalculated_score is None:

            issues.append(
                self._create_issue(
                    code="INVALID_QUALITY_SCORES",
                    dimension="general",
                    severity="medium",
                    description=(
                        "Quality scores could not "
                        "be reliably recalculated."
                    ),
                    recommendation=(
                        "Review the technical "
                        "assessment response."
                    ),
                )
            )

        elif (
            isinstance(reported_score, (int, float))
            and abs(
                reported_score - recalculated_score
            ) > 0.05
        ):

            issues.append(
                self._create_issue(
                    code="QUALITY_SCORE_MISMATCH",
                    dimension="general",
                    severity="medium",
                    description=(
                        f"Reported score: {reported_score}. "
                        f"Recalculated score: "
                        f"{recalculated_score}."
                    ),
                    recommendation=(
                        "Use the independently "
                        "recalculated score and inspect "
                        "the scoring implementation."
                    ),
                )
            )

        reported_dimensions = {
            issue.get("dimension")
            for issue in technical.get("issues", [])
        }

        for dimension, score in technical.get(
            "scores", {}
        ).items():

            if (
                isinstance(score, (int, float))
                and score < 70
                and dimension not in reported_dimensions
            ):

                issues.append(
                    self._create_issue(
                        code="UNEXPLAINED_LOW_SCORE",
                        dimension=dimension,
                        severity="medium",
                        description=(
                            f"The LLM assigned {score}/100 "
                            f"to {dimension} without "
                            "reporting a corresponding issue."
                        ),
                        recommendation=(
                            "Review the dimension score "
                            "and request supporting reasoning."
                        ),
                    )
                )

        return issues

    # ======================================================
    # FINAL DECISION ENGINE
    # ======================================================

    def _get_final_status(
        self,
        issues: list[dict],
        conflicts: list[dict],
        quality_score: float | None,
        technical: dict | None,
        missing_layers: list[str],
    ) -> str:

        actionable_issues = [
            issue
            for issue in issues
            if not issue.get("advisory_only", False)
        ]

        severities = {
            issue["severity"]
            for issue in actionable_issues
        }

        if "critical" in severities:

            return "critical_review_required"

        if "high" in severities:

            return "correction_required"

        if technical:

            if (
                technical.get("technical_verdict")
                == "incorrect"
            ):

                return "correction_required"

            if technical.get("status") in {
                "correction_required",
                "critical_review_required",
            }:

                return technical["status"]

        if missing_layers:

            return "review_required"

        if quality_score is None:

            return "review_required"

        if quality_score < self.REVIEW_THRESHOLD:

            return "correction_required"

        if (
            quality_score < self.PASS_THRESHOLD
            or conflicts
            or actionable_issues
        ):

            return "review_required"

        if any(
            issue.get("advisory_only", False)
            for issue in issues
        ):

            return "review_required"

        if technical:

            if technical.get("technical_verdict") in {
                "uncertain",
                "partially_correct",
            }:

                return "review_required"

            if technical.get("confidence") == "low":

                return "review_required"

        return "quality_screening_passed"

    # ======================================================
    # INDIVIDUAL QUESTION ASSESSMENT
    # ======================================================

    def _combine_question_results(
        self,
        index: int,
        question: InterviewQuestion,
        deterministic: dict | None,
        semantic: dict | None,
        technical: dict | None,
        require_reference_answer: bool,
    ) -> dict:

        protected = self._is_protected(question)

        issues = []

        missing_layers = []

        layer_results = {
            "deterministic": deterministic,
            "semantic": semantic,
            "technical": technical,
        }

        for source, report in layer_results.items():

            if report is None:

                missing_layers.append(source)

                continue

            issues.extend(
                self._normalize_issues(
                    report.get("issues", []),
                    source,
                )
            )

        quality_score = None

        dimension_scores = None

        reported_score = None

        if technical:

            dimension_scores = technical.get(
                "scores", {}
            )

            reported_score = technical.get(
                "quality_score"
            )

            quality_score = (
                self._calculate_quality_score(
                    dimension_scores
                )
            )

            issues.extend(
                self._check_score_consistency(
                    technical,
                    quality_score,
                )
            )

        if (
            require_reference_answer
            and not (question.reference_answer or "").strip()
        ):

            issues.append(
                self._create_issue(
                    code="MISSING_REQUIRED_REFERENCE",
                    dimension="technical_accuracy",
                    severity="high",
                    description=(
                        "A required reference "
                        "answer is missing."
                    ),
                    recommendation=(
                        "Generate and review "
                        "a reference answer."
                    ),
                )
            )

        conflicts = self._detect_conflicts(
            deterministic,
            semantic,
            technical,
        )

        status = self._get_final_status(
            issues=issues,
            conflicts=conflicts,
            quality_score=quality_score,
            technical=technical,
            missing_layers=missing_layers,
        )

        correction_required = status in {
            "correction_required",
            "critical_review_required",
        }

        if protected and correction_required:

            recommended_action = "recruiter_review"

        elif status == "critical_review_required":

            recommended_action = "manual_critical_review"

        elif correction_required:

            recommended_action = "targeted_correction"

        elif status == "review_required":

            recommended_action = "manual_review"

        else:

            recommended_action = "retain"

        issues.sort(
            key=lambda issue: self.SEVERITY_ORDER.get(
                issue["severity"], 0
            ),
            reverse=True,
        )

        return {
            "question_index": index,
            "question": question.question,
            "domain": question.domain,
            "difficulty": self._enum_value(
                question.difficulty
            ),
            "source": self._enum_value(
                question.source
            ),
            "protected": protected,
            "status": status,
            "recommended_action": recommended_action,
            "quality_score": quality_score,
            "reported_llm_score": reported_score,
            "dimension_scores": dimension_scores,
            "semantic_similarity": (
                semantic.get("weighted_similarity")
                if semantic else None
            ),
            "technical_verdict": (
                technical.get("technical_verdict")
                if technical else "not_assessed"
            ),
            "technical_accuracy_verified": False,
            "confidence": (
                technical.get("confidence")
                if technical else None
            ),
            "review_required": (
                status != "quality_screening_passed"
            ),
            "correction_required": correction_required,
            "regeneration_candidate": (
                not protected
                and status == "correction_required"
                and not missing_layers
            ),
            "missing_validation_layers": missing_layers,
            "conflict_count": len(conflicts),
            "conflicts": conflicts,
            "issue_count": len(issues),
            "issues": issues,
            "suggested_question": (
                technical.get("suggested_question")
                if technical else None
            ),
            "suggested_reference_answer": (
                technical.get(
                    "suggested_reference_answer"
                )
                if technical else None
            ),
            "layer_statuses": {
                "deterministic": (
                    deterministic.get("status")
                    if deterministic else "unavailable"
                ),
                "semantic": (
                    semantic.get("classification")
                    if semantic else "unavailable"
                ),
                "technical": (
                    technical.get("status")
                    if technical else "unavailable"
                ),
            },
        }

    # ======================================================
    # COMBINE EXISTING VALIDATION REPORTS
    # ======================================================

    def combine_reports(
        self,
        questions: list[InterviewQuestion],
        configuration: InterviewConfiguration,
        deterministic_report: dict,
        semantic_report: dict,
        technical_report: dict,
    ) -> dict:

        if not 1 <= len(questions) <= 50:

            raise ValueError(
                "Question count must be between 1 and 50"
            )

        start_time = time.perf_counter()

        deterministic_results = self._index_results(
            deterministic_report
        )

        semantic_results = self._index_results(
            semantic_report
        )

        technical_results = self._index_results(
            technical_report
        )

        results = []

        for index, question in enumerate(questions):

            result = self._combine_question_results(
                index=index,
                question=question,
                deterministic=deterministic_results.get(
                    index
                ),
                semantic=semantic_results.get(index),
                technical=technical_results.get(index),
                require_reference_answer=(
                    configuration.preferences
                    .include_reference_answers
                ),
            )

            results.append(result)

        flagged_indices = [
            item["question_index"]
            for item in results
            if item["review_required"]
        ]

        regeneration_indices = [
            item["question_index"]
            for item in results
            if item["regeneration_candidate"]
        ]

        protected_review_indices = [
            item["question_index"]
            for item in results
            if item["protected"]
            and item["review_required"]
        ]

        incomplete_indices = [
            item["question_index"]
            for item in results
            if item["missing_validation_layers"]
        ]

        conflict_indices = [
            item["question_index"]
            for item in results
            if item["conflicts"]
        ]

        scores = [
            item["quality_score"]
            for item in results
            if item["quality_score"] is not None
        ]

        overall_score = None

        if len(scores) == len(questions):

            overall_score = round(
                sum(scores) / len(scores),
                2,
            )

        layer_reports = {
            "deterministic": deterministic_report,
            "semantic": semantic_report,
            "technical": technical_report,
        }

        layer_completion = {
            name: bool(report.get("success", False))
            for name, report in layer_reports.items()
        }

        completed = (
            all(layer_completion.values())
            and not incomplete_indices
        )

        critical_count = sum(
            item["status"] == "critical_review_required"
            for item in results
        )

        correction_count = sum(
            item["status"] == "correction_required"
            for item in results
        )

        if critical_count:

            status = "critical_review_required"

        elif not completed:

            status = "degraded"

        elif correction_count:

            status = "correction_required"

        elif flagged_indices:

            status = "review_required"

        else:

            status = "quality_screening_passed"

        warnings = []

        for name, report in layer_reports.items():

            warnings.extend(
                f"{name}: {warning}"
                for warning in report.get(
                    "warnings", []
                )
            )

        warnings.append(
            "Quality scores are advisory and "
            "have not been calibrated."
        )

        warnings.append(
            "Technical accuracy has not been "
            "independently verified."
        )

        return {
            "success": completed,
            "status": status,
            "validation_type": "hybrid_quality_assessment",
            "validation_completed": completed,
            "total_questions": len(questions),
            "passed_questions": sum(
                item["status"]
                == "quality_screening_passed"
                for item in results
            ),
            "flagged_questions": len(flagged_indices),
            "correction_required_count": correction_count,
            "critical_review_count": critical_count,
            "conflict_count": sum(
                item["conflict_count"]
                for item in results
            ),
            "overall_quality_score": overall_score,
            "scores_calibrated": False,
            "technical_accuracy_verified": False,
            "review_required": bool(
                flagged_indices or not completed
            ),
            "flagged_indices": flagged_indices,
            "regeneration_indices": regeneration_indices,
            "protected_review_indices": (
                protected_review_indices
            ),
            "incomplete_indices": incomplete_indices,
            "conflict_indices": conflict_indices,
            "layer_completion": layer_completion,
            "quality_weights": self.QUALITY_WEIGHTS.copy(),
            "thresholds": {
                "pass": self.PASS_THRESHOLD,
                "review": self.REVIEW_THRESHOLD,
            },
            "providers_used": technical_report.get(
                "providers_used", []
            ),
            "reported_total_tokens": technical_report.get(
                "reported_total_tokens", 0
            ),
            "stage_timings": {
                name: report.get(
                    "processing_time_ms", 0
                )
                for name, report in layer_reports.items()
            },
            "question_results": results,
            "warnings": list(dict.fromkeys(warnings)),
            "processing_time_ms": round(
                (
                    time.perf_counter() - start_time
                ) * 1000,
                2,
            ),
        }

    # ======================================================
    # COMPLETE HYBRID VALIDATION WORKFLOW
    # ======================================================

    def validate_questions(
        self,
        questions: list[InterviewQuestion],
        candidate_context: CandidateContext,
        configuration: InterviewConfiguration,
    ) -> dict:

        if not 1 <= len(questions) <= 50:

            raise ValueError(
                "Question count must be between 1 and 50"
            )

        start_time = time.perf_counter()

        deterministic_report = self._run_validator(
            name="Deterministic validator",
            function=quality_validator.validate_questions,
            questions=questions,
            require_reference_answers=(
                configuration.preferences
                .include_reference_answers
            ),
        )

        semantic_report = self._run_validator(
            name="Semantic validator",
            function=semantic_validator.validate_questions,
            questions=questions,
            candidate_context=candidate_context,
            configuration=configuration,
        )

        technical_report = self._run_validator(
            name="Technical validator",
            function=technical_validator.validate_questions,
            questions=questions,
            candidate_context=candidate_context,
            configuration=configuration,
        )

        result = self.combine_reports(
            questions=questions,
            configuration=configuration,
            deterministic_report=deterministic_report,
            semantic_report=semantic_report,
            technical_report=technical_report,
        )

        result["stage_timings"]["hybrid_combination"] = (
            result["processing_time_ms"]
        )

        result["processing_time_ms"] = round(
            (
                time.perf_counter() - start_time
            ) * 1000,
            2,
        )

        return result


# Shared singleton

hybrid_quality_validator = HybridQualityValidator()
