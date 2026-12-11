from pydantic import BaseModel, Field, ConfigDict
from app.core.model_router import model_router
from app.core.validator import response_validator


class CandidateSchema(BaseModel):

    model_config = ConfigDict(extra="forbid")

    skills: list[str]
    experience_years: int = Field(ge=0)
    summary: str = Field(min_length=1)


response = model_router.generate(
    task="resume_analysis",
    prompt=(
        "Analyze a sample candidate with 2 years "
        "of experience in Python and SQL. "
        "Return a JSON object containing only skills "
        "as an array, experience_years as an integer "
        "and summary as a string."
    ),
    schema=CandidateSchema,
)

result = response_validator.validate_response(
    response,
    schema=CandidateSchema,
)

print("\nProvider:", response.provider)
print("Success:", response.success)
print("Schema Valid:", result.valid)
print("Data:", result.data)
print("Errors:", result.errors)

assert response.success
assert result.valid