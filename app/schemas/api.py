from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from app.schemas.interview import (
    QuestionGenerationRequest,
    InterviewQuestion,
)


# ============================================
# BASE API SCHEMA
# ============================================

class APIBaseModel(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        allow_inf_nan=False,
        str_strip_whitespace=True,
    )


# ============================================
# COMPLETE INTERVIEW GENERATION
# ============================================

class InterviewGenerationAPIRequest(APIBaseModel):

    request: QuestionGenerationRequest

    auto_regenerate_duplicates: bool = True

    enrich_reference_answers: bool = True


# ============================================
# DIFFICULTY RECOMMENDATION
# ============================================

class DifficultyRecommendationAPIRequest(APIBaseModel):

    request: QuestionGenerationRequest


# ============================================
# INDIVIDUAL QUESTION REGENERATION
# ============================================

class QuestionRegenerationAPIRequest(APIBaseModel):

    request: QuestionGenerationRequest

    questions: list[InterviewQuestion] = Field(
        min_length=1,
        max_length=50,
    )

    question_index: int = Field(
        ge=0,
        le=49,
    )

    custom_instructions: str | None = Field(
        default=None,
        max_length=3000,
    )

    approval_status: Literal[
        "draft",
        "pending_approval",
    ]

    @model_validator(mode="after")
    def validate_question_selection(self):

        if self.question_index >= len(self.questions):

            raise ValueError(
                "Question index exceeds available questions"
            )

        if (
            len(self.questions)
            != self.request.configuration.total_questions
        ):

            raise ValueError(
                "Question count does not match configuration"
            )

        selected_question = self.questions[
            self.question_index
        ]

        if (
            selected_question.source != "ai"
            or selected_question.mandatory
        ):

            raise ValueError(
                "Only non-mandatory AI questions "
                "can be regenerated"
            )

        return self


# ============================================
# SEMANTIC DUPLICATE DETECTION
# ============================================

class DuplicateDetectionAPIRequest(APIBaseModel):

    questions: list[InterviewQuestion] = Field(
        min_length=1,
        max_length=50,
    )

    include_related: bool = False


# ============================================
# REFERENCE ANSWER GENERATION
# ============================================

class ReferenceAnswerAPIRequest(APIBaseModel):

    question: str = Field(
        min_length=1,
        max_length=5000,
    )

    difficulty: Literal[
        "easy",
        "medium",
        "hard",
    ]

    domain: str | None = Field(
        default=None,
        max_length=150,
    )

    category: Literal[
        "technical",
        "coding",
        "problem_solving",
        "behavioral",
        "situational",
        "project_based",
        "role_specific",
        "personalised",
    ] | None = None

    target_skills: list[str] = Field(
        default_factory=list,
        max_length=50,
    )

    language: str = Field(
        default="en",
        min_length=2,
        max_length=20,
    )


# ============================================
# STANDARD API ERROR RESPONSE
# ============================================

class APIErrorResponse(APIBaseModel):

    success: Literal[False] = False

    error_code: str

    message: str

    details: list[str] = Field(
        default_factory=list,
    )

    # ============================================
# API RESPONSE SCHEMAS
# ============================================

from app.schemas.interview import ReferenceAnswerResponse


# ============================================
# DIFFICULTY DISTRIBUTION
# ============================================

class DifficultyDistributionAPIResponse(APIBaseModel):

    easy: int = Field(ge=0)

    medium: int = Field(ge=0)

    hard: int = Field(ge=0)


# ============================================
# DIFFICULTY RECOMMENDATION RESPONSE
# ============================================

class DifficultyRecommendationAPIResponse(APIBaseModel):

    generation_mode: Literal["ai", "manual", "hybrid"]

    total_questions: int

    manual_question_count: int

    ai_question_count: int

    difficulty_distribution: DifficultyDistributionAPIResponse

    estimated_duration_minutes: int

    domain_plans: list[dict]

    generation_tasks: list[dict]


# ============================================
# REFERENCE ANSWER COVERAGE
# ============================================

class ReferenceAnswerCoverageAPIResponse(APIBaseModel):

    total_questions: int

    questions_with_reference_answers: int

    questions_without_reference_answers: int

    coverage_percentage: float = Field(
        ge=0,
        le=100,
    )


# ============================================
# SEMANTIC DUPLICATE MATCH
# ============================================

class DuplicateMatchAPIResponse(APIBaseModel):

    first_index: int

    second_index: int

    first_question: str

    second_question: str

    first_domain: str | None

    second_domain: str | None

    first_source: str

    second_source: str

    similarity: float = Field(
        ge=-1,
        le=1,
    )

    classification: Literal[
        "exact_duplicate",
        "potential_duplicate",
        "high_overlap",
        "related",
    ]

    action: Literal[
        "retain",
        "recruiter_review",
        "review_overlap",
        "regenerate_ai_question",
    ]

    regeneration_index: int | None = None


# ============================================
# DUPLICATE DETECTION RESPONSE
# ============================================

class DuplicateDetectionAPIResponse(APIBaseModel):

    success: bool

    status: Literal["completed", "degraded"]

    total_questions: int

    total_comparisons: int

    semantic_analysis_available: bool

    exact_duplicate_count: int

    potential_duplicate_count: int

    high_overlap_count: int

    related_count: int

    regeneration_required: bool

    regeneration_indices: list[int]

    review_required: bool

    matches: list[DuplicateMatchAPIResponse]

    thresholds: dict[str, float]

    processing_time_ms: float

    warnings: list[str]


# ============================================
# QUESTION REGENERATION RESPONSE
# ============================================

class QuestionRegenerationAPIResponse(APIBaseModel):

    success: bool

    question_index: int

    original_question: InterviewQuestion

    replacement_question: InterviewQuestion | None = None

    questions: list[InterviewQuestion]

    total_questions: int

    approval_status: Literal[
        "draft",
        "pending_approval",
    ]

    semantic_review_required: bool | None = None

    providers_used: list[str]

    total_tokens: int

    attempts: int

    processing_time_ms: float

    warnings: list[str]


# ============================================
# INTERVIEW GENERATION RESPONSE
# ============================================


class QualityValidationAPIResponse(APIBaseModel):

    enabled: bool

    initial_report: dict | None = None

    final_report: dict | None = None

    technical_accuracy_verified: Literal[False] = False


class QualityCorrectionAPIResponse(APIBaseModel):

    enabled: bool

    maximum_corrections: int = Field(ge=0)

    report: dict | None = None


class InterviewGenerationAPIResponse(APIBaseModel):

    success: bool

    status: Literal[
        "completed",
        "review_required",
        "generation_failed",
        "validation_failed",
    ]

    approval_status: Literal[
        "draft",
        "pending_approval",
    ]

    total_questions: int

    expected_questions: int

    ai_question_count: int | None = None

    manual_question_count: int | None = None

    difficulty_distribution: (
        DifficultyDistributionAPIResponse | None
    ) = None

    estimated_duration_minutes: int | None = None

    language: str | None = None

    generation_mode: str | None = None

    questions: list[InterviewQuestion]

    duplicate_analysis: dict | None = None

    regeneration: dict | None = None

    reference_answers: dict[
        str,
        ReferenceAnswerCoverageAPIResponse,
    ] | None = None

    semantic_review_required: bool | None = None

    reference_review_required: bool | None = None


    recruiter_approval_required: bool = True

    quality_review_required: bool | None = None

    quality_validation: (
        QualityValidationAPIResponse | None
    ) = None

    quality_correction: (
        QualityCorrectionAPIResponse | None
    ) = None

    quality_validation_tokens: int | None = Field(
        default=None,
        ge=0,
    )

    quality_correction_tokens: int | None = Field(
        default=None,
        ge=0,
    )

    reported_pipeline_tokens: int | None = Field(
        default=None,
        ge=0,
    )

    providers_used: list[str]

    generation_and_regeneration_tokens: int | None = None

    total_tokens: int | None = None

    stage_timings: dict[str, float]

    processing_time_ms: float

    warnings: list[str]

    errors: list[str]


# ============================================
# REFERENCE ANSWER RESPONSE
# ============================================

class ReferenceAnswerAPIResponse(ReferenceAnswerResponse):

    pass