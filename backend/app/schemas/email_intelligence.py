from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmailIntelligenceResult(BaseModel):
    """
    Validated intelligence extracted from an incoming email.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        allow_inf_nan=False,
    )

    category: Literal[
        "order_inquiry",
        "shipping_update",
        "delivery_issue",
        "payment_issue",
        "refund_request",
        "cancellation_request",
        "customer_complaint",
        "general_inquiry",
        "other",
    ]

    confidence_score: float = Field(
        ge=0.0,
        le=1.0,
        description="Model-reported confidence in the classification.",
    )

    summary: str = Field(
        min_length=1,
        max_length=1000,
        description="Concise factual summary of the original email.",
    )

    priority: Literal[
        "low",
        "medium",
        "high",
        "critical",
    ]

    priority_score: float = Field(
        ge=0.0,
        le=100.0,
        description="Numerical priority score.",
    )

    sentiment: Literal[
        "positive",
        "neutral",
        "negative",
        "mixed",
    ]

    urgency_reason: str = Field(
        min_length=1,
        max_length=1000,
        description="Evidence supporting the assigned urgency.",
    )

    extracted_entities: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Explicitly stated entities from the original email. "
            "Never infer missing values."
        ),
    )

    missing_information: list[str] = Field(
        default_factory=list,
        description="Information missing to resolve the customer's issue.",
    )

    @field_validator("extracted_entities")
    @classmethod
    def validate_extracted_entities(cls, entities):
        for key, value in entities.items():
            if not key.strip():
                raise ValueError("Entity names cannot be empty.")

            if not value.strip():
                raise ValueError(
                    f"Entity value for '{key}' cannot be empty."
                )

        return entities

    @field_validator("missing_information")
    @classmethod
    def validate_missing_information(cls, items):
        for item in items:
            if not item.strip():
                raise ValueError(
                    "Missing-information entries cannot be empty."
                )

        return items