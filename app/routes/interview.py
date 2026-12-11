
from fastapi import APIRouter, Depends, HTTPException

from app.core.service_auth import require_service_api_key

from app.interview_intelligence.interview_pipeline import (
    interview_pipeline,
)

from app.interview_intelligence.difficulty_manager import (
    difficulty_manager,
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

from app.schemas.interview import ReferenceAnswerRequest

from app.schemas.api import (
    InterviewGenerationAPIRequest,
    InterviewGenerationAPIResponse,
    DifficultyRecommendationAPIRequest,
    DifficultyRecommendationAPIResponse,
    QuestionRegenerationAPIRequest,
    QuestionRegenerationAPIResponse,
    DuplicateDetectionAPIRequest,
    DuplicateDetectionAPIResponse,
    ReferenceAnswerAPIRequest,
    ReferenceAnswerAPIResponse,
)


router = APIRouter(
    prefix="/interview",
    tags=["Interview Intelligence"],
    dependencies=[Depends(require_service_api_key)],
)


# ==========================================================
# 1. COMPLETE INTERVIEW GENERATION
# ==========================================================

@router.post(
    "/generate",
    response_model=InterviewGenerationAPIResponse,
    summary="Generate complete interview questions",
)
def generate_interview(
    payload: InterviewGenerationAPIRequest,
):

    try:

        result = interview_pipeline.generate_interview(
            request=payload.request,
            auto_regenerate_duplicates=(
                payload.auto_regenerate_duplicates
            ),
            enrich_reference_answers=(
                payload.enrich_reference_answers
            ),
        )

        return InterviewGenerationAPIResponse.model_validate(
            result
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Interview generation failed",
        ) from None


# ==========================================================
# 2. DIFFICULTY RECOMMENDATION
# ==========================================================

@router.post(
    "/difficulty",
    response_model=DifficultyRecommendationAPIResponse,
    summary="Recommend interview difficulty distribution",
)
def recommend_difficulty(
    payload: DifficultyRecommendationAPIRequest,
):

    try:

        result = difficulty_manager.get_interview_generation_plan(
            configuration=payload.request.configuration,
            candidate_context=payload.request.candidate_context,
        )

        return DifficultyRecommendationAPIResponse.model_validate(
            result
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Difficulty recommendation failed",
        ) from None


# ==========================================================
# 3. QUESTION REGENERATION
# ==========================================================

@router.post(
    "/regenerate",
    response_model=QuestionRegenerationAPIResponse,
    summary="Regenerate an individual interview question",
)
def regenerate_question(
    payload: QuestionRegenerationAPIRequest,
):

    try:

        result = question_regenerator.regenerate_question(
            request=payload.request,
            questions=payload.questions,
            question_index=payload.question_index,
            custom_instructions=payload.custom_instructions,
            approval_status=payload.approval_status,
        )

        return QuestionRegenerationAPIResponse.model_validate(
            result
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Question regeneration failed",
        ) from None


# ==========================================================
# 4. DUPLICATE QUESTION DETECTION
# ==========================================================

@router.post(
    "/duplicates",
    response_model=DuplicateDetectionAPIResponse,
    summary="Detect duplicate and overlapping questions",
)
def detect_duplicates(
    payload: DuplicateDetectionAPIRequest,
):

    try:

        result = duplicate_detector.analyze_questions(
            questions=payload.questions,
            include_related=payload.include_related,
        )

        return DuplicateDetectionAPIResponse.model_validate(
            result
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Duplicate detection failed",
        ) from None


# ==========================================================
# 5. REFERENCE ANSWER GENERATION
# ==========================================================

@router.post(
    "/reference-answer",
    response_model=ReferenceAnswerAPIResponse,
    summary="Generate reference answer and evaluation criteria",
)
def generate_reference_answer(
    payload: ReferenceAnswerAPIRequest,
):

    try:

        request = ReferenceAnswerRequest(
            **payload.model_dump(
                exclude={"category"}
            )
        )

        result = (
            reference_answer_generator.generate_reference_answer(
                request=request,
                category=payload.category,
            )
        )

        return ReferenceAnswerAPIResponse.model_validate(
            result
        )

    except RuntimeError:

        raise HTTPException(
            status_code=503,
            detail="Reference answer generation unavailable",
        ) from None

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Reference answer generation failed",
        ) from None
