
"""
HireIQ AI Engine
Semantic Question Relevance Validator

Uses local BGE-M3 embeddings to assess interview
question relevance without external LLM API calls.
"""

import time
import numpy as np

from app.core.embedding_service import embedding_service

from app.schemas.interview import (
    InterviewQuestion,
    CandidateContext,
    InterviewConfiguration,
)


class SemanticQuestionValidator:

    WEIGHTS = {
        "jd_relevance": 0.45,
        "domain_alignment": 0.35,
        "resume_relevance": 0.20,
    }

    # Provisional thresholds.
    # Must be calibrated using recruiter-reviewed data.

    STRONG_THRESHOLD = 0.75
    MODERATE_THRESHOLD = 0.60

    def _build_resume_context(
        self,
        candidate: CandidateContext,
    ) -> str:

        return "\n".join([
            f"Resume summary: {candidate.resume_summary}",
            "Candidate skills: "
            + ", ".join(candidate.candidate_skills),
            "Matched skills: "
            + ", ".join(candidate.matched_skills),
        ])

    def _build_jd_context(
        self,
        candidate: CandidateContext,
    ) -> str:

        return "\n".join([
            f"Job title: {candidate.job_title or ''}",
            f"Job description: {candidate.jd_summary}",
            "Required skills: "
            + ", ".join(candidate.required_skills),
            "Skills requiring assessment: "
            + ", ".join(candidate.missing_skills),
        ])

    def _build_domain_context(
        self,
        question: InterviewQuestion,
        configuration: InterviewConfiguration,
    ) -> str | None:

        if not question.domain:
            return None

        domain_name = question.domain.strip()

        for domain in configuration.domains:

            if (
                domain.domain_name.casefold()
                == domain_name.casefold()
            ):

                return "\n".join([
                    f"Interview domain: {domain.domain_name}",
                    "Recruiter focus skills: "
                    + ", ".join(domain.focus_skills),
                ])

        return f"Interview domain: {domain_name}"

    def _cosine_similarity(
        self,
        first: np.ndarray,
        second: np.ndarray,
    ) -> float:

        denominator = (
            np.linalg.norm(first)
            * np.linalg.norm(second)
        )

        if denominator <= 0:
            raise ValueError("Invalid embedding norm")

        similarity = np.dot(first, second) / denominator

        return float(
            np.clip(similarity, -1.0, 1.0)
        )

    def _classify_similarity(
        self,
        score: float,
    ) -> str:

        if score >= self.STRONG_THRESHOLD:
            return "strong"

        if score >= self.MODERATE_THRESHOLD:
            return "moderate"

        return "weak"

    def _weighted_similarity(
        self,
        scores: dict,
    ) -> float:

        available_weight = sum(
            self.WEIGHTS[key]
            for key, value in scores.items()
            if value is not None
        )

        if available_weight <= 0:
            raise ValueError(
                "No semantic scores available"
            )

        weighted_sum = sum(
            self.WEIGHTS[key] * value
            for key, value in scores.items()
            if value is not None
        )

        return weighted_sum / available_weight

    # ======================================================
    # SEMANTIC VALIDATION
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

        resume_context = self._build_resume_context(
            candidate_context
        )

        jd_context = self._build_jd_context(
            candidate_context
        )

        # Deduplicate embedding inputs.
        # Shared contexts are encoded only once.

        texts = []
        text_indices = {}

        def register_text(text: str) -> int:

            if text not in text_indices:

                text_indices[text] = len(texts)
                texts.append(text)

            return text_indices[text]

        resume_index = register_text(
            resume_context
        )

        jd_index = register_text(
            jd_context
        )

        question_metadata = []

        for index, question in enumerate(questions):

            question_embedding_index = register_text(
                question.question
            )

            domain_context = self._build_domain_context(
                question,
                configuration,
            )

            domain_index = (
                register_text(domain_context)
                if domain_context
                else None
            )

            question_metadata.append({
                "question_index": index,
                "question_embedding_index": (
                    question_embedding_index
                ),
                "domain_embedding_index": domain_index,
            })

        # Single batched embedding operation.

        try:

            embeddings = np.asarray(
                embedding_service.encode(
                    texts,
                    normalize=True,
                ),
                dtype=np.float32,
            )

            if (
                embeddings.ndim != 2
                or embeddings.shape[0] != len(texts)
                or not np.isfinite(embeddings).all()
                or np.any(
                    np.linalg.norm(
                        embeddings, axis=1
                    ) <= 0
                )
            ):

                raise ValueError(
                    "Invalid embedding response"
                )

        except Exception:

            return {
                "success": False,
                "status": "degraded",
                "semantic_validation_completed": False,
                "total_questions": len(questions),
                "overall_semantic_similarity": None,
                "review_required": True,
                "flagged_indices": [],
                "question_results": [],
                "warnings": [
                    "Semantic validation unavailable. "
                    "Questions require independent review."
                ],
                "processing_time_ms": round(
                    (
                        time.perf_counter() - start_time
                    ) * 1000,
                    2,
                ),
            }

        results = []

        for metadata in question_metadata:

            index = metadata["question_index"]

            question = questions[index]

            question_vector = embeddings[
                metadata["question_embedding_index"]
            ]

            resume_similarity = self._cosine_similarity(
                question_vector,
                embeddings[resume_index],
            )

            jd_similarity = self._cosine_similarity(
                question_vector,
                embeddings[jd_index],
            )

            domain_index = metadata[
                "domain_embedding_index"
            ]

            domain_similarity = None

            if domain_index is not None:

                domain_similarity = (
                    self._cosine_similarity(
                        question_vector,
                        embeddings[domain_index],
                    )
                )

            scores = {
                "resume_relevance": resume_similarity,
                "jd_relevance": jd_similarity,
                "domain_alignment": domain_similarity,
            }

            weighted_similarity = (
                self._weighted_similarity(scores)
            )

            classification = (
                self._classify_similarity(
                    weighted_similarity
                )
            )

            issues = []

            if jd_similarity < self.MODERATE_THRESHOLD:

                issues.append({
                    "code": "POSSIBLE_LOW_JD_RELEVANCE",
                    "severity": "medium",
                    "message": (
                        "Question may have limited semantic "
                        "alignment with the job requirements."
                    ),
                })

            if (
                domain_similarity is not None
                and domain_similarity
                < self.MODERATE_THRESHOLD
            ):

                issues.append({
                    "code": "POSSIBLE_DOMAIN_MISMATCH",
                    "severity": "medium",
                    "message": (
                        "Question may have limited alignment "
                        "with its configured interview domain."
                    ),
                })

            if classification == "weak":

                issues.append({
                    "code": "LOW_SEMANTIC_SIMILARITY",
                    "severity": "medium",
                    "message": (
                        "Combined semantic similarity "
                        "is below the provisional threshold."
                    ),
                })

            # Low resume similarity alone is not an issue.
            # Questions may assess missing required skills.

            source = str(
                getattr(
                    question.source,
                    "value",
                    question.source,
                )
            )

            protected = (
                question.mandatory
                or source != "ai"
            )

            results.append({
                "question_index": index,
                "question": question.question,
                "domain": question.domain,
                "source": source,
                "protected": protected,
                "resume_similarity": round(
                    resume_similarity, 4
                ),
                "jd_similarity": round(
                    jd_similarity, 4
                ),
                "domain_similarity": (
                    round(domain_similarity, 4)
                    if domain_similarity is not None
                    else None
                ),
                "weighted_similarity": round(
                    weighted_similarity, 4
                ),
                "classification": classification,
                "review_required": bool(issues),
                "issues": issues,
            })

        flagged_indices = [
            result["question_index"]
            for result in results
            if result["review_required"]
        ]

        overall_similarity = float(
            np.mean([
                result["weighted_similarity"]
                for result in results
            ])
        )

        return {
            "success": True,
            "status": (
                "review_required"
                if flagged_indices
                else "semantic_screening_passed"
            ),
            "semantic_validation_completed": True,
            "total_questions": len(questions),
            "strong_relevance_count": sum(
                result["classification"] == "strong"
                for result in results
            ),
            "moderate_relevance_count": sum(
                result["classification"] == "moderate"
                for result in results
            ),
            "weak_relevance_count": sum(
                result["classification"] == "weak"
                for result in results
            ),
            "overall_semantic_similarity": round(
                overall_similarity, 4
            ),
            "unique_texts_encoded": len(texts),
            "flagged_indices": flagged_indices,
            "review_required": bool(flagged_indices),
            "weights": self.WEIGHTS.copy(),
            "thresholds": {
                "strong": self.STRONG_THRESHOLD,
                "moderate": self.MODERATE_THRESHOLD,
            },
            "thresholds_calibrated": False,
            "question_results": results,
            "warnings": [
                "Semantic similarity is not a calibrated "
                "measure of question quality or correctness."
            ],
            "processing_time_ms": round(
                (
                    time.perf_counter() - start_time
                ) * 1000,
                2,
            ),
        }


# Shared singleton

semantic_validator = SemanticQuestionValidator()
