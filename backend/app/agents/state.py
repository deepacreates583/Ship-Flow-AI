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
    summary: str
    priority: Literal["low", "medium", "high", "critical"]
    sentiment: Literal["positive", "neutral", "negative", "mixed"]
    urgency_reason: str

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