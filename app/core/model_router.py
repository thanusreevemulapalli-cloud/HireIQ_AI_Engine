
from dataclasses import dataclass
from typing import Optional

from pydantic import BaseModel

from app.config import settings

from app.core.fallback_manager import fallback_manager

from app.providers.base import ProviderResponse


# ==========================================
# TASK CONFIGURATION
# ==========================================

@dataclass(frozen=True)
class TaskConfig:

    provider: str

    temperature: float

    max_tokens: int

    json_mode: bool = True


# ==========================================
# AI MODEL ROUTER
# ==========================================

class ModelRouter:

    def __init__(self):

        self.task_configs = {

            # ==================================
            # DOCUMENT INTELLIGENCE
            # ==================================

            "resume_analysis": TaskConfig(
                provider="gemini",
                temperature=0.2,
                max_tokens=4096,
                json_mode=True,
            ),

            "resume_summary": TaskConfig(
                provider="gemini",
                temperature=0.2,
                max_tokens=2048,
                json_mode=True,
            ),

            "ats_analysis": TaskConfig(
                provider="gemini",
                temperature=0.1,
                max_tokens=4096,
                json_mode=True,
            ),

            "skill_extraction": TaskConfig(
                provider="gemini",
                temperature=0.1,
                max_tokens=2048,
                json_mode=True,
            ),

            "jd_summary": TaskConfig(
                provider="groq",
                temperature=0.2,
                max_tokens=2048,
                json_mode=True,
            ),

            "jd_analysis": TaskConfig(
                provider="gemini",
                temperature=0.2,
                max_tokens=4096,
                json_mode=True,
            ),

            "experience_extraction": TaskConfig(
                provider="gemini",
                temperature=0.1,
                max_tokens=2048,
                json_mode=True,
            ),

            "relevance_analysis": TaskConfig(
                provider="gemini",
                temperature=0.1,
                max_tokens=2048,
                json_mode=True,
            ),


            # ==================================
            # INTERVIEW INTELLIGENCE
            # ==================================

            # Automatic and hybrid difficulty
            # recommendation

            "difficulty_recommendation": TaskConfig(
                provider="gemini",
                temperature=0.1,
                max_tokens=1024,
                json_mode=True,
            ),

            # Easy interview questions

            "easy_questions": TaskConfig(
                provider="groq",
                temperature=0.5,
                max_tokens=4096,
                json_mode=True,
            ),

            # Medium interview questions

            "medium_questions": TaskConfig(
                provider="groq",
                temperature=0.5,
                max_tokens=4096,
                json_mode=True,
            ),

            # Hard interview questions

            "hard_questions": TaskConfig(
                provider="gemini",
                temperature=0.5,
                max_tokens=4096,
                json_mode=True,
            ),

            # Recruiter-customized AI questions

            "custom_questions": TaskConfig(
                provider="gemini",
                temperature=0.4,
                max_tokens=4096,
                json_mode=True,
            ),

            # Reference answer generation

            "reference_answers": TaskConfig(
                provider="gemini",
                temperature=0.2,
                max_tokens=4096,
                json_mode=True,
            ),


            # ==================================
            # QUESTION QUALITY INTELLIGENCE
            # ==================================

            # LLM-based technical quality assessment
            # Evaluates technical correctness,
            # relevance, difficulty, clarity,
            # time feasibility and fairness.

            "technical_quality_assessment": TaskConfig(
                provider="gemini",
                temperature=0.1,
                max_tokens=4096,
                json_mode=True,
            ),


            # ==================================
            # GENERAL AI TASKS
            # ==================================

            "general": TaskConfig(
                provider=settings.PRIMARY_PROVIDER,
                temperature=settings.TEMPERATURE,
                max_tokens=settings.MAX_OUTPUT_TOKENS,
                json_mode=False,
            ),
        }


    # ======================================
    # GET TASK CONFIGURATION
    # ======================================

    def get_task_config(
        self,
        task: str,
    ) -> TaskConfig:

        task = task.strip().lower()

        if task not in self.task_configs:

            raise ValueError(
                f"Unsupported AI task: {task}"
            )

        return self.task_configs[task]


    # ======================================
    # GET PREFERRED PROVIDER
    # ======================================

    def get_provider_for_task(
        self,
        task: str,
    ) -> str:

        config = self.get_task_config(task)

        return config.provider


    # ======================================
    # GENERATE AI RESPONSE
    # ======================================

    def generate(
        self,
        task: str,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        json_mode: Optional[bool] = None,
        schema: Optional[type[BaseModel]] = None,
    ) -> ProviderResponse:

        # Validate prompt

        if not isinstance(prompt, str):

            raise ValueError(
                "Prompt must be a string"
            )

        if not prompt.strip():

            raise ValueError(
                "Prompt cannot be empty"
            )

        # Retrieve task configuration

        config = self.get_task_config(task)

        # Resolve temperature

        final_temperature = (
            config.temperature
            if temperature is None
            else temperature
        )

        # Resolve maximum output tokens

        final_max_tokens = (
            config.max_tokens
            if max_tokens is None
            else max_tokens
        )

        # Resolve JSON response mode

        final_json_mode = (
            config.json_mode
            if json_mode is None
            else json_mode
        )


        # ==================================
        # PARAMETER VALIDATION
        # ==================================

        if (
            isinstance(final_temperature, bool)
            or not isinstance(
                final_temperature, (int, float)
            )
            or not 0 <= final_temperature <= 1
        ):

            raise ValueError(
                "Temperature must be between 0 and 1"
            )

        if (
            isinstance(final_max_tokens, bool)
            or not isinstance(final_max_tokens, int)
            or final_max_tokens <= 0
        ):

            raise ValueError(
                "Maximum tokens must be a positive integer"
            )

        if not isinstance(final_json_mode, bool):

            raise ValueError(
                "JSON mode must be a boolean"
            )


        # ==================================
        # PYDANTIC SCHEMA VALIDATION
        # ==================================

        if schema is not None:

            if (
                not isinstance(schema, type)
                or not issubclass(schema, BaseModel)
            ):

                raise ValueError(
                    "Schema must be a Pydantic BaseModel class"
                )

            # Structured schema requires JSON mode

            final_json_mode = True


        # ==================================
        # EXECUTE THROUGH FALLBACK MANAGER
        # ==================================

        response = fallback_manager.generate(

            prompt=prompt,

            system_prompt=system_prompt,

            preferred_provider=config.provider,

            temperature=final_temperature,

            max_tokens=final_max_tokens,

            json_mode=final_json_mode,

            schema=schema,
        )

        return response


    # ======================================
    # GET SUPPORTED TASKS
    # ======================================

    def get_supported_tasks(self) -> list[str]:

        return list(
            self.task_configs.keys()
        )


    # ======================================
    # GET COMPLETE ROUTING TABLE
    # ======================================

    def get_routing_table(self) -> dict:

        routing_table = {}

        for task, config in self.task_configs.items():

            provider_order = (
                fallback_manager.get_provider_order(
                    config.provider
                )
            )

            routing_table[task] = {

                "primary_provider": config.provider,

                "fallback_providers": provider_order[1:],

                "temperature": config.temperature,

                "max_tokens": config.max_tokens,

                "json_mode": config.json_mode,
            }

        return routing_table


    # ======================================
    # GET ROUTER STATUS
    # ======================================

    def get_status(self) -> dict:

        return {

            "total_supported_tasks": len(
                self.task_configs
            ),

            "routing_table": self.get_routing_table(),

            "fallback_enabled": (
                settings.ENABLE_PROVIDER_FALLBACK
            ),
        }


# ==========================================
# SHARED MODEL ROUTER INSTANCE
# ==========================================

model_router = ModelRouter()
