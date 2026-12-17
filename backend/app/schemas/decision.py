from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DecisionResult(BaseModel):
    """
    Validated business decision produced by ShipFlow AI.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        allow_inf_nan=False,
    )

    recommended_action: Literal[
        "respond",
        "request_information",
        "escalate",
        "manual_review",
    ]

    decision_reason: str = Field(
        min_length=1,
        max_length=1000,
    )

    risk_level: Literal[
        "low",
        "medium",
        "high",
        "critical",
    ]

    requires_human_approval: bool = True

    decision_status: Literal[
        "completed",
        "failed",
    ]