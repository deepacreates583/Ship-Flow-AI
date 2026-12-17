from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.agents.state import EmailAgentState
from app.schemas.decision import DecisionResult


class DecisionContext(BaseModel):
    """Validated intelligence required by the decision engine."""

    model_config = ConfigDict(
        extra="ignore",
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

    confidence_score: float = Field(ge=0.0, le=1.0)
    priority: Literal["low", "medium", "high", "critical"]
    priority_score: float = Field(ge=0.0, le=100.0)
    sentiment: Literal["positive", "neutral", "negative", "mixed"]
    missing_information: list[str] = Field(default_factory=list)


SENSITIVE_CATEGORIES = {
    "refund_request",
    "cancellation_request",
    "payment_issue",
}

HIGH_RISK_CATEGORIES = {
    "delivery_issue",
    "customer_complaint",
}


def calculate_risk_level(context: DecisionContext) -> str:
    """Calculate operational risk deterministically."""

    if context.priority == "critical" or context.priority_score >= 90:
        return "critical"

    if (
        context.priority == "high"
        or context.priority_score >= 70
        or context.category in SENSITIVE_CATEGORIES
        or context.confidence_score < 0.65
    ):
        return "high"

    if (
        context.priority == "medium"
        or context.priority_score >= 40
        or context.category in HIGH_RISK_CATEGORIES
    ):
        return "medium"

    return "low"


def make_decision(context: DecisionContext) -> DecisionResult:
    """Apply deterministic business decision rules."""

    risk_level = calculate_risk_level(context)

    if risk_level == "critical":
        action = "escalate"
        reason = (
            "Critical priority detected. "
            "The email requires immediate human attention."
        )

    elif context.confidence_score < 0.65:
        action = "manual_review"
        reason = (
            "AI classification confidence is below the "
            "minimum decision threshold."
        )

    elif context.category in SENSITIVE_CATEGORIES:
        action = "manual_review"
        reason = (
            "The email concerns a financially or operationally "
            "sensitive request requiring human verification."
        )

    elif (
        context.category == "customer_complaint"
        and context.sentiment == "negative"
    ):
        action = "escalate"
        reason = "A negative customer complaint requires human attention."

    elif context.missing_information:
        action = "request_information"
        reason = (
            "Required information is missing. "
            "A clarification response is recommended."
        )

    elif risk_level == "high":
        action = "escalate"
        reason = "High operational priority requires human attention."

    else:
        action = "respond"
        reason = (
            "The email contains sufficient information "
            "for a standard response draft."
        )

    return DecisionResult(
        recommended_action=action,
        decision_reason=reason,
        risk_level=risk_level,
        requires_human_approval=True,
        decision_status="completed",
    )


def evaluate_email_decision(
    state: EmailAgentState,
) -> DecisionResult:
    """Validate and evaluate email intelligence safely."""

    try:
        context = DecisionContext.model_validate(state)
        return make_decision(context)

    except (ValidationError, ValueError, TypeError):
        return DecisionResult(
            recommended_action="manual_review",
            decision_reason=(
                "Decision could not be completed because "
                "the supplied email intelligence was invalid "
                "or incomplete."
            ),
            risk_level="high",
            requires_human_approval=True,
            decision_status="failed",
        )


def evaluate_decision_node(state: EmailAgentState) -> dict:
    """LangGraph decision node with safe failure handling."""

    try:
        result = evaluate_email_decision(state)

        if result.decision_status == "failed":
            return {
                "recommended_action": result.recommended_action,
                "decision_reason": result.decision_reason,
                "risk_level": result.risk_level,
                "decision_status": "failed",
                "processing_status": "failed",
                "draft_reply": "",
                "requires_human_approval": True,
                "errors": [
                    *state.get("errors", []),
                    "Decision engine could not validate email intelligence.",
                ],
            }

        terminal_actions = {"escalate", "manual_review"}

        return {
            "recommended_action": result.recommended_action,
            "decision_reason": result.decision_reason,
            "risk_level": result.risk_level,
            "decision_status": "completed",
            "processing_status": (
                "completed"
                if result.recommended_action in terminal_actions
                else "processing"
            ),
            "requires_human_approval": True,
        }

    except Exception:
        return {
            "recommended_action": "manual_review",
            "decision_reason": (
                "An unexpected decision-engine error occurred. "
                "Human review is required."
            ),
            "risk_level": "high",
            "decision_status": "failed",
            "processing_status": "failed",
            "draft_reply": "",
            "requires_human_approval": True,
            "errors": [
                *state.get("errors", []),
                "Decision evaluation failed unexpectedly. "
                "Human review is required.",
            ],
        }