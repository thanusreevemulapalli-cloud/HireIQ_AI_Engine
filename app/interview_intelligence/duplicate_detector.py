import time
import unicodedata

import numpy as np

from app.core.embedding_service import embedding_service
from app.schemas.interview import InterviewQuestion
from app.utils.logger import logger


class DuplicateDetector:
    """
    Detects exact duplicates and semantic overlap
    without deleting recruiter-provided questions.
    """

    def __init__(
        self,
        duplicate_threshold: float = 0.95,
        overlap_threshold: float = 0.85,
        related_threshold: float = 0.75,
    ):

        if not (
            0 <= related_threshold
            < overlap_threshold
            < duplicate_threshold
            <= 1
        ):
            raise ValueError("Invalid similarity thresholds")

        self.duplicate_threshold = duplicate_threshold
        self.overlap_threshold = overlap_threshold
        self.related_threshold = related_threshold

    @staticmethod
    def normalize_question(question: str) -> str:

        question = unicodedata.normalize(
            "NFC",
            question,
        )

        # Preserve punctuation and case because they
        # may be meaningful in programming questions.
        return " ".join(question.split())

    @staticmethod
    def is_protected(question: InterviewQuestion) -> bool:

        return (
            question.mandatory
            or question.source != "ai"
        )

    def classify_similarity(
        self,
        similarity: float,
    ) -> str:

        if similarity >= self.duplicate_threshold:
            return "potential_duplicate"

        if similarity >= self.overlap_threshold:
            return "high_overlap"

        if similarity >= self.related_threshold:
            return "related"

        return "distinct"

    def get_recommended_action(
        self,
        first_question: InterviewQuestion,
        second_question: InterviewQuestion,
        first_index: int,
        second_index: int,
        classification: str,
    ) -> dict:

        first_protected = self.is_protected(
            first_question
        )

        second_protected = self.is_protected(
            second_question
        )

        if classification == "related":

            return {
                "action": "retain",
                "regeneration_index": None,
            }

        if first_protected and second_protected:

            return {
                "action": "recruiter_review",
                "regeneration_index": None,
            }

        # Semantic similarity alone is insufficient
        # to establish that two questions are duplicates.
        if classification != "exact_duplicate":

            return {
                "action": "review_overlap",
                "regeneration_index": None,
            }

        if first_protected:

            regeneration_index = second_index

        elif second_protected:

            regeneration_index = first_index

        else:

            regeneration_index = second_index

        return {
            "action": "regenerate_ai_question",
            "regeneration_index": regeneration_index,
        }

    def analyze_questions(
        self,
        questions: list[InterviewQuestion],
        include_related: bool = False,
    ) -> dict:

        start_time = time.perf_counter()

        if not isinstance(questions, list):
            raise ValueError("Questions must be a list")

        if len(questions) > 50:
            raise ValueError(
                "Maximum 50 questions per analysis"
            )

        if any(
            not isinstance(question, InterviewQuestion)
            for question in questions
        ):
            raise ValueError(
                "Invalid interview question objects"
            )

        total_questions = len(questions)

        normalized_questions = [
            self.normalize_question(question.question)
            for question in questions
        ]

        warnings = []
        matches = []

        exact_duplicate_count = 0
        potential_duplicate_count = 0
        high_overlap_count = 0
        related_count = 0

        semantic_analysis_available = True
        similarity_matrix = None

        # Generate embeddings once for the entire batch.
        if total_questions > 1:

            try:

                similarity_matrix = (
                    embedding_service
                    .calculate_similarity_matrix(
                        [
                            question.question
                            for question in questions
                        ]
                    )
                )

                if similarity_matrix.shape != (
                    total_questions,
                    total_questions,
                ):
                    raise ValueError(
                        "Invalid similarity matrix shape"
                    )

                if not np.isfinite(
                    similarity_matrix
                ).all():
                    raise ValueError(
                        "Invalid similarity values"
                    )

            except (RuntimeError, ValueError) as exc:

                semantic_analysis_available = False
                similarity_matrix = None

                warnings.append(
                    "Semantic analysis unavailable. "
                    "Only exact-text detection was performed."
                )

                logger.warning(
                    "Semantic duplicate detection degraded "
                    "| error=%s",
                    type(exc).__name__,
                )

        # Compare every unique pair.
        for i in range(total_questions):

            for j in range(i + 1, total_questions):

                first_question = questions[i]
                second_question = questions[j]

                if (
                    normalized_questions[i]
                    == normalized_questions[j]
                ):

                    similarity = 1.0
                    classification = "exact_duplicate"
                    exact_duplicate_count += 1

                elif similarity_matrix is not None:

                    similarity = float(
                        similarity_matrix[i][j]
                    )

                    classification = (
                        self.classify_similarity(
                            similarity
                        )
                    )

                    if classification == "distinct":
                        continue

                    if classification == "potential_duplicate":
                        potential_duplicate_count += 1

                    elif classification == "high_overlap":
                        high_overlap_count += 1

                    elif classification == "related":

                        related_count += 1

                        if not include_related:
                            continue

                else:

                    continue

                recommendation = (
                    self.get_recommended_action(
                        first_question=first_question,
                        second_question=second_question,
                        first_index=i,
                        second_index=j,
                        classification=classification,
                    )
                )

                matches.append(
                    {
                        "first_index": i,
                        "second_index": j,
                        "first_question":
                            first_question.question,
                        "second_question":
                            second_question.question,
                        "first_domain":
                            first_question.domain,
                        "second_domain":
                            second_question.domain,
                        "first_source":
                            first_question.source,
                        "second_source":
                            second_question.source,
                        "similarity": round(similarity, 4),
                        "classification": classification,
                        "action": recommendation["action"],
                        "regeneration_index":
                            recommendation[
                                "regeneration_index"
                            ],
                    }
                )

        matches.sort(
            key=lambda match: match["similarity"],
            reverse=True,
        )

        regeneration_indices = sorted(
            {
                match["regeneration_index"]
                for match in matches
                if match["regeneration_index"] is not None
            }
        )

        review_required = any(
            match["action"] in (
                "recruiter_review",
                "review_overlap",
            )
            for match in matches
        )

        processing_time = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        result = {
            "success": True,
            "status": (
                "completed"
                if semantic_analysis_available
                else "degraded"
            ),
            "total_questions": total_questions,
            "total_comparisons": (
                total_questions
                * (total_questions - 1)
                // 2
            ),
            "semantic_analysis_available":
                semantic_analysis_available,
            "exact_duplicate_count":
                exact_duplicate_count,
            "potential_duplicate_count":
                potential_duplicate_count,
            "high_overlap_count":
                high_overlap_count,
            "related_count":
                related_count,
            "regeneration_required":
                bool(regeneration_indices),
            "regeneration_indices":
                regeneration_indices,
            "review_required":
                review_required,
            "matches": matches,
            "thresholds": {
                "duplicate": self.duplicate_threshold,
                "overlap": self.overlap_threshold,
                "related": self.related_threshold,
            },
            "processing_time_ms": processing_time,
            "warnings": warnings,
        }

        logger.info(
            "Duplicate analysis completed "
            "| questions=%s | exact=%s "
            "| potential=%s | overlap=%s | status=%s",
            total_questions,
            exact_duplicate_count,
            potential_duplicate_count,
            high_overlap_count,
            result["status"],
        )

        return result


# Shared singleton instance
duplicate_detector = DuplicateDetector()