from typing import Optional, Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    model_validator,
)


class InterviewBaseModel(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        allow_inf_nan=False,
        str_strip_whitespace=True,
    )


# ==========================================
# SUPPORTED TYPES
# ==========================================

DifficultyLevel = Literal[
    "easy",
    "medium",
    "hard",
]

DifficultySelectionMode = Literal[
    "manual",
    "automatic",
    "hybrid",
]

GenerationMode = Literal[
    "ai",
    "manual",
    "hybrid",
]

QuestionCategory = Literal[
    "technical",
    "coding",
    "problem_solving",
    "behavioral",
    "situational",
    "project_based",
    "role_specific",
    "personalised",
]

QuestionSource = Literal[
    "ai",
    "manual",
    "recruiter_domain",
    "recruiter_personalised",
]

InterviewApprovalStatus = Literal[
    "draft",
    "pending_approval",
    "approved",
    "locked",
]


# ==========================================
# CANDIDATE CONTEXT
# ==========================================

class CandidateContext(InterviewBaseModel):

    resume_summary: str = Field(min_length=1)

    jd_summary: str = Field(min_length=1)

    job_title: Optional[str] = None

    candidate_skills: list[str] = Field(
        default_factory=list
    )

    required_skills: list[str] = Field(
        default_factory=list
    )

    matched_skills: list[str] = Field(
        default_factory=list
    )

    missing_skills: list[str] = Field(
        default_factory=list
    )

    experience_years: Optional[float] = Field(
        default=None, ge=0
    )

    ats_score: Optional[float] = Field(
        default=None, ge=0, le=100
    )

    relevance_score: Optional[float] = Field(
        default=None, ge=0, le=100
    )


# ==========================================
# DIFFICULTY DISTRIBUTION
# ==========================================

class DifficultyDistribution(InterviewBaseModel):

    easy: int = Field(default=3, ge=0, le=50)

    medium: int = Field(default=4, ge=0, le=50)

    hard: int = Field(default=3, ge=0, le=50)

    @property
    def total_questions(self) -> int:

        return self.easy + self.medium + self.hard

    @model_validator(mode="after")
    def validate_total(self):

        if not 1 <= self.total_questions <= 50:

            raise ValueError(
                "Total questions must be between 1 and 50"
            )

        return self


# ==========================================
# RECRUITER MANDATORY DOMAIN QUESTIONS
# ==========================================

class MandatoryQuestion(InterviewBaseModel):

    question: str = Field(
        min_length=1,
        max_length=5000,
        str_strip_whitespace=False,
    )

    difficulty: DifficultyLevel

    category: QuestionCategory = "technical"

    target_skills: list[str] = Field(
        default_factory=list
    )

    reference_answer: Optional[str] = None

    evaluation_criteria: list[str] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_question(self):

        if not self.question.strip():
            raise ValueError("Question cannot be blank")

        return self


# ==========================================
# RECRUITER PERSONALISED QUESTIONS
# ==========================================

class PersonalisedQuestion(InterviewBaseModel):

    question: str = Field(
        min_length=1,
        max_length=5000,
        str_strip_whitespace=False,
    )

    difficulty: DifficultyLevel = "easy"

    category: QuestionCategory = "personalised"

    required: bool = True

    include_in_interview: bool = True

    reference_answer: Optional[str] = None

    evaluation_criteria: list[str] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_question(self):

        if not self.question.strip():
            raise ValueError("Question cannot be blank")

        if self.required and not self.include_in_interview:

            raise ValueError(
                "Mandatory personalised questions "
                "cannot be excluded"
            )

        return self


# ==========================================
# DYNAMIC DOMAIN CONFIGURATION
# ==========================================

class DomainConfiguration(InterviewBaseModel):

    domain_name: str = Field(
        min_length=1,
        max_length=150,
    )

    total_questions: int = Field(
        ge=1,
        le=50,
    )

    difficulty_mode: DifficultySelectionMode = "manual"

    difficulty_distribution: Optional[
        DifficultyDistribution
    ] = None

    focus_skills: list[str] = Field(
        default_factory=list
    )

    mandatory_questions: list[MandatoryQuestion] = Field(
        default_factory=list,
        max_length=50,
    )

    custom_instructions: Optional[str] = None

    @property
    def manual_question_count(self) -> int:

        return len(self.mandatory_questions)

    @property
    def ai_question_count(self) -> int:

        return (
            self.total_questions
            - self.manual_question_count
        )

    @model_validator(mode="after")
    def validate_domain(self):

        if self.manual_question_count > self.total_questions:

            raise ValueError(
                "Mandatory questions exceed domain question count"
            )

        distribution = self.difficulty_distribution

        if self.difficulty_mode == "manual":

            if distribution is None:

                raise ValueError(
                    "Manual mode requires a difficulty distribution"
                )

            if distribution.total_questions != self.total_questions:

                raise ValueError(
                    "Difficulty distribution must equal "
                    "domain total questions"
                )

        elif self.difficulty_mode == "automatic":

            if distribution is not None:

                raise ValueError(
                    "Automatic mode must not specify "
                    "a fixed difficulty distribution"
                )

        elif self.difficulty_mode == "hybrid":

            if distribution is None:

                raise ValueError(
                    "Hybrid mode requires minimum "
                    "difficulty counts"
                )

            if distribution.total_questions > self.total_questions:

                raise ValueError(
                    "Hybrid minimum counts exceed domain total"
                )

        if self.difficulty_mode == "manual":

            for level in ("easy", "medium", "hard"):

                manual_count = sum(
                    q.difficulty == level
                    for q in self.mandatory_questions
                )

                allowed_count = getattr(
                    distribution,
                    level,
                )

                if manual_count > allowed_count:

                    raise ValueError(
                        f"Mandatory {level} questions "
                        "exceed the configured count"
                    )

        return self


# ==========================================
# RECRUITER PREFERENCES
# ==========================================

class RecruiterPreferences(InterviewBaseModel):

    focus_skills: list[str] = Field(
        default_factory=list
    )

    preferred_categories: list[QuestionCategory] = Field(
        default_factory=list
    )

    excluded_topics: list[str] = Field(
        default_factory=list
    )

    custom_instructions: Optional[str] = None

    language: str = Field(
        default="en",
        min_length=2,
        max_length=20,
    )

    include_reference_answers: bool = True

    include_follow_up_questions: bool = False


# ==========================================
# COMPLETE INTERVIEW CONFIGURATION
# ==========================================

class InterviewConfiguration(InterviewBaseModel):

    total_questions: int = Field(
        ge=1,
        le=50,
    )

    generation_mode: GenerationMode = "hybrid"

    domains: list[DomainConfiguration] = Field(
        default_factory=list,
        max_length=50,
    )

    personalised_questions: list[
        PersonalisedQuestion
    ] = Field(
        default_factory=list,
        max_length=50,
    )

    preferences: RecruiterPreferences = Field(
        default_factory=RecruiterPreferences
    )

    @property
    def domain_question_count(self) -> int:

        return sum(
            domain.total_questions
            for domain in self.domains
        )

    @property
    def personalised_question_count(self) -> int:

        return sum(
            q.include_in_interview
            for q in self.personalised_questions
        )

    @property
    def mandatory_domain_question_count(self) -> int:

        return sum(
            domain.manual_question_count
            for domain in self.domains
        )

    @property
    def manual_question_count(self) -> int:

        return (
            self.mandatory_domain_question_count
            + self.personalised_question_count
        )

    @property
    def ai_question_count(self) -> int:

        return (
            self.total_questions
            - self.manual_question_count
        )

    @model_validator(mode="after")
    def validate_configuration(self):

        domain_names = [
            domain.domain_name.casefold()
            for domain in self.domains
        ]

        if len(domain_names) != len(set(domain_names)):

            raise ValueError(
                "Duplicate domain names are not allowed"
            )

        configured_total = (
            self.domain_question_count
            + self.personalised_question_count
        )

        if configured_total != self.total_questions:

            raise ValueError(
                "Domain questions and selected personalised "
                "questions must equal total interview questions"
            )

        if self.generation_mode == "ai":

            if self.manual_question_count > 0:

                raise ValueError(
                    "AI-only mode cannot contain "
                    "recruiter-provided questions"
                )

        elif self.generation_mode == "manual":

            if self.ai_question_count > 0:

                raise ValueError(
                    "Manual mode requires all questions "
                    "to be provided by the recruiter"
                )

        elif self.generation_mode == "hybrid":

            if (
                self.manual_question_count == 0
                or self.ai_question_count == 0
            ):

                raise ValueError(
                    "Hybrid mode requires both AI-generated "
                    "and recruiter-provided questions"
                )

        return self


# ==========================================
# INDIVIDUAL INTERVIEW QUESTION
# ==========================================

class InterviewQuestion(InterviewBaseModel):

    question: str = Field(
        min_length=1,
        max_length=5000,
        str_strip_whitespace=False,
    )

    domain: Optional[str] = None

    difficulty: DifficultyLevel

    category: QuestionCategory

    source: QuestionSource = "ai"

    mandatory: bool = False

    target_skills: list[str] = Field(
        default_factory=list
    )

    reference_answer: Optional[str] = None

    expected_keywords: list[str] = Field(
        default_factory=list
    )

    evaluation_criteria: list[str] = Field(
        default_factory=list
    )

    follow_up_questions: list[str] = Field(
        default_factory=list
    )

    estimated_time_minutes: int = Field(
        default=2,
        ge=1,
        le=60,
    )

    @model_validator(mode="after")
    def validate_question(self):

        if not self.question.strip():
            raise ValueError("Question cannot be blank")

        return self


# ==========================================
# QUESTION GENERATION REQUEST
# ==========================================

class QuestionGenerationRequest(InterviewBaseModel):

    candidate_context: CandidateContext

    configuration: InterviewConfiguration


# ==========================================
# AI GENERATED QUESTION BATCH
# ==========================================

class GeneratedQuestionBatch(InterviewBaseModel):

    questions: list[InterviewQuestion] = Field(
        min_length=1,
        max_length=50,
    )


# ==========================================
# REFERENCE ANSWERS
# ==========================================

class ReferenceAnswerRequest(InterviewBaseModel):

    question: str = Field(min_length=1)

    difficulty: DifficultyLevel

    domain: Optional[str] = None

    target_skills: list[str] = Field(
        default_factory=list
    )

    language: str = "en"


class ReferenceAnswerResponse(InterviewBaseModel):

    reference_answer: str = Field(min_length=1)

    expected_keywords: list[str] = Field(
        default_factory=list
    )

    evaluation_criteria: list[str] = Field(
        default_factory=list
    )

    alternative_answers: list[str] = Field(
        default_factory=list
    )


# ==========================================
# DUPLICATE DETECTION
# ==========================================

class DuplicateDetectionResult(InterviewBaseModel):

    original_count: int = Field(ge=0)

    unique_count: int = Field(ge=0)

    duplicate_count: int = Field(ge=0)

    unique_questions: list[InterviewQuestion] = Field(
        default_factory=list
    )


# ==========================================
# FINAL QUESTION GENERATION RESPONSE
# ==========================================

class QuestionGenerationResponse(InterviewBaseModel):

    success: bool

    total_questions: int = Field(ge=0)

    easy_count: int = Field(ge=0)

    medium_count: int = Field(ge=0)

    hard_count: int = Field(ge=0)

    ai_question_count: int = Field(default=0, ge=0)

    manual_question_count: int = Field(default=0, ge=0)

    approval_status: InterviewApprovalStatus = "draft"

    questions: list[InterviewQuestion] = Field(
        default_factory=list
    )

    providers_used: list[str] = Field(
        default_factory=list
    )

    total_tokens: int = Field(default=0, ge=0)

    processing_time_ms: float = Field(
        default=0,
        ge=0,
    )

    warnings: list[str] = Field(
        default_factory=list
    )