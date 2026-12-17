from email.utils import parseaddr

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    ValidationError,
)
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.state import EmailAgentState
from app.agents.prompts import (
    EMAIL_ANALYSIS_SYSTEM_PROMPT,
    EMAIL_REPLY_SYSTEM_PROMPT,
)
from app.schemas.email_intelligence import EmailIntelligenceResult
from app.core.config import settings


# Backward-compatible name for existing imports.
EmailAnalysis = EmailIntelligenceResult


class IncomingEmailInput(BaseModel):
    """
    Validated input received before email intelligence processing.
    """

    model_config = ConfigDict(
        extra="ignore",
        str_strip_whitespace=True,
    )

    sender: EmailStr
    subject: str = Field(default="", max_length=500)
    body: str = Field(default="", max_length=50000)

    @classmethod
    def from_state(cls, state: EmailAgentState):
        sender = state.get("sender", "")
        subject = state.get("subject", "")
        body = state.get("body", "")

        if not isinstance(sender, str):
            raise ValueError("Email sender must be a string.")

        if not isinstance(subject, str):
            raise ValueError("Email subject must be a string.")

        if not isinstance(body, str):
            raise ValueError("Email body must be a string.")

        if not subject.strip() and not body.strip():
            raise ValueError(
                "Email subject and body cannot both be empty."
            )

        _, parsed_sender = parseaddr(sender.strip())

        if not parsed_sender:
            raise ValueError(
                "A valid sender email address is required."
            )

        return cls(
            sender=parsed_sender,
            subject=subject,
            body=body,
        )


class ReplyDraft(BaseModel):
    """
    Validated reply draft. This model never sends an email.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    draft_reply: str = Field(
        min_length=1,
        max_length=10000,
        description=(
            "A professional email reply grounded in supplied context."
        ),
    )


def get_gemini_model():
    """
    Create the configured Gemini model.
    """

    if not settings.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not configured.")

    return ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
        temperature=0,
    )


def validate_model_result(result, schema):
    """
    Validate structured model output before using it.
    """

    if isinstance(result, schema):
        return result

    if isinstance(result, dict):
        return schema.model_validate(result)

    raise ValueError(
        "The AI model returned an unexpected response format."
    )


def analyze_email_node(state: EmailAgentState) -> dict:
    """
    Validate and analyze an incoming email.

    Every execution starts with a clean reply-draft state.
    """

    clean_draft_state = {
        "draft_reply": "",
        "requires_human_approval": False,
    }

    try:
        validated_email = IncomingEmailInput.from_state(state)

        email_content = f"""
Sender: {validated_email.sender}
Subject: {validated_email.subject}

Original Email Body:
{validated_email.body}
"""

        model = get_gemini_model()

        structured_model = model.with_structured_output(
            EmailIntelligenceResult
        )

        raw_result = structured_model.invoke(
            [
                SystemMessage(content=EMAIL_ANALYSIS_SYSTEM_PROMPT),
                HumanMessage(content=email_content),
            ]
        )

        result = validate_model_result(
            raw_result,
            EmailIntelligenceResult,
        )

        return {
            "category": result.category,
            "confidence_score": result.confidence_score,
            "summary": result.summary,
            "priority": result.priority,
            "priority_score": result.priority_score,
            "sentiment": result.sentiment,
            "urgency_reason": result.urgency_reason,
            "extracted_entities": result.extracted_entities,
            "missing_information": result.missing_information,
            "processing_status": "completed",
            "errors": [],
            **clean_draft_state,
        }

    except ValidationError:
        return {
            "processing_status": "failed",
            "errors": [
                "Email analysis failed: input or AI response validation failed."
            ],
            **clean_draft_state,
        }

    except ValueError as exc:
        return {
            "processing_status": "failed",
            "errors": [
                f"Email analysis failed: {str(exc)}"
            ],
            **clean_draft_state,
        }

    except Exception:
        return {
            "processing_status": "failed",
            "errors": [
                "Email analysis failed: the AI service is unavailable or returned an unexpected error."
            ],
            **clean_draft_state,
        }


def generate_reply_node(state: EmailAgentState) -> dict:
    """
    Generate a validated reply draft without sending the email.
    """

    try:
        subject = state.get("subject", "") or ""
        body = state.get("body", "") or ""
        summary = state.get("summary", "") or ""
        category = state.get("category", "") or ""
        missing_information = state.get(
            "missing_information", []
        ) or []

        if not isinstance(body, str) or not body.strip():
            raise ValueError(
                "Email body is required to generate a reply."
            )

        if not isinstance(subject, str):
            raise ValueError("Email subject must be a string.")

        if not isinstance(summary, str):
            raise ValueError("Email summary must be a string.")

        if not isinstance(category, str):
            raise ValueError("Email category must be a string.")

        if not isinstance(missing_information, list):
            raise ValueError(
                "Missing-information data must be a list."
            )

        if not all(
            isinstance(item, str) and item.strip()
            for item in missing_information
        ):
            raise ValueError(
                "Missing-information entries must be non-empty strings."
            )

        email_context = f"""
Original Email Subject:
{subject}

Original Email Body:
{body}

Validated Email Summary:
{summary}

Email Category:
{category}

Missing Information:
{missing_information}
"""

        model = get_gemini_model()

        structured_model = model.with_structured_output(
            ReplyDraft
        )

        raw_result = structured_model.invoke(
            [
                SystemMessage(content=EMAIL_REPLY_SYSTEM_PROMPT),
                HumanMessage(content=email_context),
            ]
        )

        result = validate_model_result(
            raw_result,
            ReplyDraft,
        )

        return {
            "draft_reply": result.draft_reply,
            "requires_human_approval": True,
            "processing_status": "completed",
            "errors": [],
        }

    except ValidationError:
        return {
            "draft_reply": "",
            "requires_human_approval": False,
            "processing_status": "failed",
            "errors": [
                "Reply generation failed: the AI returned an invalid draft."
            ],
        }

    except ValueError as exc:
        return {
            "draft_reply": "",
            "requires_human_approval": False,
            "processing_status": "failed",
            "errors": [
                f"Reply generation failed: {str(exc)}"
            ],
        }

    except Exception:
        return {
            "draft_reply": "",
            "requires_human_approval": False,
            "processing_status": "failed",
            "errors": [
                "Reply generation failed: the AI service is unavailable or returned an unexpected error."
            ],
        }