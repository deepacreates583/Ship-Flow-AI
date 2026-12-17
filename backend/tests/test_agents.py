from unittest.mock import patch

import pytest

from app.agents.nodes import (
    EmailAnalysis,
    ReplyDraft,
    IncomingEmailInput,
    analyze_email_node,
    generate_reply_node,
)
from app.agents.workflow import run_email_agent


class FakeStructuredModel:
    def __init__(self, schema, should_fail=False):
        self.schema = schema
        self.should_fail = should_fail

    def invoke(self, messages):
        if self.should_fail:
            raise RuntimeError("Simulated Gemini failure")

        if self.schema == EmailAnalysis:
            return EmailAnalysis(
                category="delivery_issue",
                confidence_score=0.95,
                summary="Customer reports a delayed delivery.",
                priority="high",
                priority_score=85,
                sentiment="negative",
                urgency_reason="Customer reports a delivery problem.",
                extracted_entities={"order_id": "ORD-12345"},
                missing_information=["Expected delivery date"],
            )

        if self.schema == ReplyDraft:
            return ReplyDraft(
                draft_reply=(
                    "Hello, thank you for contacting us. "
                    "We are reviewing your delivery concern."
                )
            )

        raise ValueError("Unexpected schema")


class FakeGeminiModel:
    def __init__(self, should_fail=False):
        self.should_fail = should_fail

    def with_structured_output(self, schema):
        return FakeStructuredModel(
            schema,
            should_fail=self.should_fail,
        )


@pytest.fixture
def sample_email():
    return {
        "email_id": "test-001",
        "sender": "customer@example.com",
        "recipient": "support@example.com",
        "subject": "My delivery is delayed",
        "body": "My order has not arrived yet. Please help.",
        "processing_status": "pending",
        "errors": [],
    }


# EXISTING WORKFLOW TESTS

def test_email_analysis_and_reply_success(sample_email):
    with patch(
        "app.agents.nodes.get_gemini_model",
        return_value=FakeGeminiModel(),
    ):
        result = run_email_agent(sample_email)

    assert result["category"] == "delivery_issue"
    assert result["confidence_score"] == 0.95
    assert result["summary"]
    assert result["priority"] == "high"
    assert result["priority_score"] == 85
    assert result["sentiment"] == "negative"
    assert result["urgency_reason"]
    assert result["extracted_entities"]["order_id"] == "ORD-12345"
    assert "Expected delivery date" in result["missing_information"]
    assert result["draft_reply"]
    assert result["requires_human_approval"] is True
    assert result["processing_status"] == "completed"
    assert result["errors"] == []


def test_analysis_failure_stops_workflow(sample_email):
    with patch(
        "app.agents.nodes.get_gemini_model",
        side_effect=RuntimeError("Simulated analysis failure"),
    ):
        result = run_email_agent(sample_email)

    assert result["processing_status"] == "failed"
    assert result["errors"]
    assert result["draft_reply"] == ""
    assert result["requires_human_approval"] is False
def test_reply_generation_failure(sample_email):
    call_count = {"value": 0}

    def fake_model():
        call_count["value"] += 1

        if call_count["value"] == 1:
            return FakeGeminiModel()

        return FakeGeminiModel(should_fail=True)

    with patch(
        "app.agents.nodes.get_gemini_model",
        side_effect=fake_model,
    ):
        result = run_email_agent(sample_email)

    assert result["category"] == "delivery_issue"
    assert result["confidence_score"] == 0.95
    assert result["processing_status"] == "failed"
    assert result["requires_human_approval"] is False
    assert result["draft_reply"] == ""
    assert any(
        "Reply generation failed" in error
        for error in result["errors"]
    )


def test_empty_email_is_rejected(sample_email):
    sample_email["subject"] = ""
    sample_email["body"] = ""

    result = run_email_agent(sample_email)

    assert result["processing_status"] == "failed"
    assert any(
        "cannot both be empty" in error
        for error in result["errors"]
    )


# PHASE 3.4.2: INPUT VALIDATION TESTS

def test_valid_email_input_is_accepted(sample_email):
    result = IncomingEmailInput.from_state(sample_email)

    assert result.sender == "customer@example.com"
    assert result.subject == "My delivery is delayed"
    assert result.body == "My order has not arrived yet. Please help."


def test_sender_with_display_name_is_accepted(sample_email):
    sample_email["sender"] = "John Doe <john@example.com>"

    result = IncomingEmailInput.from_state(sample_email)

    assert result.sender == "john@example.com"


def test_missing_sender_is_rejected(sample_email):
    del sample_email["sender"]

    with pytest.raises(ValueError):
        IncomingEmailInput.from_state(sample_email)


def test_invalid_sender_address_is_rejected(sample_email):
    sample_email["sender"] = "not-a-valid-email"

    with pytest.raises(ValueError):
        IncomingEmailInput.from_state(sample_email)


def test_subject_exceeding_limit_is_rejected(sample_email):
    sample_email["subject"] = "A" * 501

    with pytest.raises(ValueError):
        IncomingEmailInput.from_state(sample_email)


def test_body_exceeding_limit_is_rejected(sample_email):
    sample_email["body"] = "A" * 50001

    with pytest.raises(ValueError):
        IncomingEmailInput.from_state(sample_email)


@pytest.mark.parametrize(
    "field,value",
    [
        ("sender", 123),
        ("subject", 123),
        ("body", 123),
    ],
)
def test_non_string_email_fields_are_rejected(
    sample_email,
    field,
    value,
):
    sample_email[field] = value

    with pytest.raises(ValueError):
        IncomingEmailInput.from_state(sample_email)


def test_invalid_input_does_not_call_gemini(sample_email):
    sample_email["sender"] = "invalid-email"

    with patch(
        "app.agents.nodes.get_gemini_model"
    ) as mock_model:
        result = analyze_email_node(sample_email)

    assert result["processing_status"] == "failed"
    assert result["errors"]
    mock_model.assert_not_called()


# PHASE 3.4.3: FAILURE HANDLING AND RELIABILITY TESTS

def test_invalid_analysis_model_response_is_rejected(sample_email):
    with patch(
        "app.agents.nodes.get_gemini_model",
    ) as mock_model:
        mock_model.return_value.with_structured_output.return_value.invoke.return_value = {
            "category": "invalid_category",
            "confidence_score": 0.95,
        }

        result = analyze_email_node(sample_email)

    assert result["processing_status"] == "failed"
    assert result["errors"]


def test_unexpected_analysis_response_type_is_rejected(sample_email):
    with patch(
        "app.agents.nodes.get_gemini_model",
    ) as mock_model:
        mock_model.return_value.with_structured_output.return_value.invoke.return_value = (
            "unexpected response"
        )

        result = analyze_email_node(sample_email)

    assert result["processing_status"] == "failed"
    assert result["errors"]


def test_reply_generation_returns_validated_draft(sample_email):
    state = {
        **sample_email,
        "summary": "Customer reports a delayed delivery.",
        "category": "delivery_issue",
        "missing_information": ["Expected delivery date"],
    }

    with patch(
        "app.agents.nodes.get_gemini_model",
        return_value=FakeGeminiModel(),
    ):
        result = generate_reply_node(state)

    assert result["draft_reply"]
    assert result["requires_human_approval"] is True
    assert result["processing_status"] == "completed"


def test_invalid_reply_response_clears_draft(sample_email):
    state = {
        **sample_email,
        "summary": "Customer reports a delayed delivery.",
        "category": "delivery_issue",
        "missing_information": [],
    }

    with patch(
        "app.agents.nodes.get_gemini_model",
    ) as mock_model:
        mock_model.return_value.with_structured_output.return_value.invoke.return_value = {
            "unexpected_field": "invalid response"
        }

        result = generate_reply_node(state)

    assert result["processing_status"] == "failed"
    assert result["draft_reply"] == ""
    assert result["requires_human_approval"] is False
    assert result["errors"]


def test_reply_generation_provider_failure_clears_draft(sample_email):
    state = {
        **sample_email,
        "summary": "Customer reports a delayed delivery.",
        "category": "delivery_issue",
        "missing_information": [],
    }

    with patch(
        "app.agents.nodes.get_gemini_model",
        side_effect=RuntimeError("Sensitive internal provider details"),
    ):
        result = generate_reply_node(state)

    assert result["processing_status"] == "failed"
    assert result["draft_reply"] == ""
    assert result["requires_human_approval"] is False
    assert "Sensitive internal provider details" not in str(result["errors"])


def test_empty_reply_is_rejected(sample_email):
    state = {
        **sample_email,
        "summary": "Customer reports a delayed delivery.",
        "category": "delivery_issue",
        "missing_information": [],
    }

    with patch(
        "app.agents.nodes.get_gemini_model",
    ) as mock_model:
        mock_model.return_value.with_structured_output.return_value.invoke.return_value = {
            "draft_reply": "   "
        }

        result = generate_reply_node(state)

    assert result["processing_status"] == "failed"
    assert result["draft_reply"] == ""
    assert result["requires_human_approval"] is False
