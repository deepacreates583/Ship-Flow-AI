from typing import Any, Literal, TypedDict


class EmailAgentState(TypedDict, total=False):
    """
    Shared state passed between ShipFlow AI LangGraph nodes.
    """

    # Original email data
    email_id: str
    sender: str
    recipient: str
    subject: str
    body: str
    received_at: str

    # Email intelligence
    category: str
    confidence_score: float
    summary: str
    priority: Literal["low", "medium", "high", "critical"]
    priority_score: float
    sentiment: Literal["positive", "neutral", "negative", "mixed"]
    urgency_reason: str
    extracted_entities: dict[str, str]
    missing_information: list[str]

    # Reply generation
    draft_reply: str
    requires_human_approval: bool

    # Processing metadata
    processing_status: Literal[
        "pending",
        "processing",
        "completed",
        "failed",
    ]

    errors: list[str]
    metadata: dict[str, Any]