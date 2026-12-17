from typing import Literal

from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.state import EmailAgentState
from app.agents.prompts import (
    EMAIL_ANALYSIS_SYSTEM_PROMPT,
    EMAIL_REPLY_SYSTEM_PROMPT,
    EMAIL_CLASSIFICATION_CATEGORIES,
    EMAIL_PRIORITY_LEVELS,
    EMAIL_SENTIMENT_LABELS,
)
from app.core.config import settings


class EmailAnalysis(BaseModel):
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

    summary: str = Field(description="A concise factual summary of the email.")

    priority: Literal["low", "medium", "high", "critical"]

    sentiment: Literal["positive", "neutral", "negative", "mixed"]

    urgency_reason: str = Field(
        description="Explain the reason for the assigned priority."
    )


class ReplyDraft(BaseModel):
    draft_reply: str = Field(
        description="A professional email reply grounded in the supplied context."
    )


def get_gemini_model():
    if not settings.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not configured.")

    return ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
        temperature=0,
    )


def analyze_email_node(state: EmailAgentState) -> dict:
    """
    Analyze an email and return validated intelligence.
    """

    try:
        subject = state.get("subject", "")
        body = state.get("body", "")
        sender = state.get("sender", "")

        if not subject.strip() and not body.strip():
            raise ValueError("Email subject and body cannot both be empty.")

        email_content = f"""
        Sender: {sender}
        Subject: {subject}
        Email Body:
        {body}
        """

        model = get_gemini_model()
        structured_model = model.with_structured_output(EmailAnalysis)

        result = structured_model.invoke(
            [
                SystemMessage(content=EMAIL_ANALYSIS_SYSTEM_PROMPT),
                HumanMessage(content=email_content),
            ]
        )

        if result.category not in EMAIL_CLASSIFICATION_CATEGORIES:
            raise ValueError("Invalid email category returned.")

        if result.priority not in EMAIL_PRIORITY_LEVELS:
            raise ValueError("Invalid email priority returned.")

        if result.sentiment not in EMAIL_SENTIMENT_LABELS:
            raise ValueError("Invalid email sentiment returned.")

        return {
            "category": result.category,
            "summary": result.summary,
            "priority": result.priority,
            "sentiment": result.sentiment,
            "urgency_reason": result.urgency_reason,
            "processing_status": "completed",
            "errors": [],
        }

    except Exception as exc:
        return {
            "processing_status": "failed",
            "errors": [f"Email analysis failed: {str(exc)}"],
        }


def generate_reply_node(state: EmailAgentState) -> dict:
    """
    Generate a reply draft without sending the email.
    """

    try:
        subject = state.get("subject", "")
        body = state.get("body", "")
        summary = state.get("summary", "")
        category = state.get("category", "")

        if not body.strip():
            raise ValueError("Email body is required to generate a reply.")

        email_context = f"""
        Original Email Subject: {subject}

        Original Email Body:
        {body}

        Validated Email Summary:
        {summary}

        Email Category:
        {category}
        """

        model = get_gemini_model()
        structured_model = model.with_structured_output(ReplyDraft)

        result = structured_model.invoke(
            [
                SystemMessage(content=EMAIL_REPLY_SYSTEM_PROMPT),
                HumanMessage(content=email_context),
            ]
        )

        if not result.draft_reply.strip():
            raise ValueError("The model returned an empty reply.")

        return {
            "draft_reply": result.draft_reply,
            "requires_human_approval": True,
            "errors": [],
        }

    except Exception as exc:
        return {
            "processing_status": "failed",
            "requires_human_approval": True,
            "errors": [f"Reply generation failed: {str(exc)}"],
        }