from unittest.mock import patch

import pytest

from app.agents.nodes import EmailAnalysis, ReplyDraft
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
                summary="Customer reports a delayed delivery.",
                priority="high",
                sentiment="negative",
                urgency_reason="Customer reports a delivery problem.",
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


def test_email_analysis_and_reply_success(sample_email):
    with patch(
        "app.agents.nodes.get_gemini_model",
        return_value=FakeGeminiModel(),
    ):
        result = run_email_agent(sample_email)

    assert result["category"] == "delivery_issue"
    assert result["summary"]
    assert result["priority"] == "high"
    assert result["sentiment"] == "negative"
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
    assert "draft_reply" not in result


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
    assert result["processing_status"] == "failed"
    assert result["requires_human_approval"] is True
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