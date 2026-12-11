import json
from dataclasses import dataclass, field
from typing import Any, Optional

from pydantic import BaseModel, ValidationError

from app.providers.base import ProviderResponse


@dataclass
class ValidationResult:

    valid: bool
    data: Optional[dict] = None
    errors: list[str] = field(default_factory=list)


class ResponseValidator:

    def parse_json(
        self,
        content: str,
    ) -> ValidationResult:

        if not isinstance(content, str) or not content.strip():

            return ValidationResult(
                valid=False,
                errors=["Response content is empty"],
            )

        try:

            data = json.loads(content)

            if not isinstance(data, dict):

                return ValidationResult(
                    valid=False,
                    errors=["Expected a JSON object"],
                )

            return ValidationResult(
                valid=True,
                data=data,
            )

        except (ValueError, TypeError):

            return ValidationResult(
                valid=False,
                errors=["Invalid JSON response"],
            )

    def validate_required_fields(
        self,
        data: dict,
        required_fields: list[str],
    ) -> list[str]:

        errors = []

        for name in required_fields:

            if name not in data:

                errors.append(
                    f"Missing required field: {name}"
                )

            elif data[name] is None:

                errors.append(
                    f"Null required field: {name}"
                )

        return errors

    def validate_field_types(
        self,
        data: dict,
        field_types: dict[str, type],
    ) -> list[str]:

        errors = []

        for name, expected_type in field_types.items():

            if name not in data:
                continue

            value = data[name]

            if not isinstance(value, expected_type) or (
                expected_type in (int, float)
                and isinstance(value, bool)
            ):

                errors.append(
                    f"Invalid type for {name}: "
                    f"expected {expected_type.__name__}"
                )

        return errors

    def validate_range(
        self,
        value: Any,
        minimum: float,
        maximum: float,
        field_name: str,
    ) -> list[str]:

        if isinstance(value, bool) or not isinstance(
            value, (int, float)
        ):

            return [
                f"{field_name} must be numeric"
            ]

        if not minimum <= value <= maximum:

            return [
                f"{field_name} must be between "
                f"{minimum} and {maximum}"
            ]

        return []

    def validate_schema(
        self,
        data: dict,
        schema: type[BaseModel],
    ) -> ValidationResult:

        try:

            validated = schema.model_validate(
                data,
                strict=True,
            )

            return ValidationResult(
                valid=True,
                data=validated.model_dump(),
            )

        except ValidationError as error:

            errors = []

            for item in error.errors():

                location = ".".join(
                    str(part)
                    for part in item["loc"]
                )

                errors.append(
                    f"{location}: {item['type']}"
                )

            return ValidationResult(
                valid=False,
                errors=errors,
            )

    def validate_response(
        self,
        response: ProviderResponse,
        required_fields: Optional[list[str]] = None,
        field_types: Optional[dict[str, type]] = None,
        schema: Optional[type[BaseModel]] = None,
    ) -> ValidationResult:

        if not response.success:

            return ValidationResult(
                valid=False,
                errors=["AI provider request failed"],
            )

        result = self.parse_json(
            response.content or ""
        )

        if not result.valid:
            return result

        data = result.data
        errors = []

        if required_fields:

            errors.extend(
                self.validate_required_fields(
                    data,
                    required_fields,
                )
            )

        if field_types:

            errors.extend(
                self.validate_field_types(
                    data,
                    field_types,
                )
            )

        if errors:

            return ValidationResult(
                valid=False,
                errors=errors,
            )

        if schema:

            return self.validate_schema(
                data,
                schema,
            )

        return ValidationResult(
            valid=True,
            data=data,
        )


# Shared Response Validator instance
response_validator = ResponseValidator()