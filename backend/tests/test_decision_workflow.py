from unittest.mock import patch

import pytest

from app.agents.nodes import EmailAnalysis, ReplyDraft
from app.agents.workflow import run_email_agent
from app.schemas.decision import DecisionResult


class FakeStructuredModel:
    def __init__(self, result):
        self.result = result

    def invoke(self, messages):
        return self.result


class FakeGeminiModel:
    def with_structured_output(self, schema):
        if schema == EmailAnalysis:
            return FakeStructuredModel(
                EmailAnalysis(
                    category="general_inquiry",
                    confidence_score=0.98,
                    summary="Customer asks about an order.",
                    priority="low",
                    priority_score=10,
                    sentiment="neutral",
                    urgency_reason="No urgent issue detected.",
                    extracted_entities={},
                    missing_information=[],
                )
            )

        if schema == ReplyDraft:
            return FakeStructuredModel(
                ReplyDraft(
                    draft_reply="Thank you for contacting ShipFlow AI."
                )
            )

        raise ValueError("Unexpected schema")


@pytest.fixture
def sample_email():
    return {
        "email_id": "phase-4-integration-test",
        "sender": "customer@example.com",
        "recipient": "support@example.com",
        "subject": "Order inquiry",
        "body": "I would like an update about my order.",
        "processing_status": "pending",
        "errors": [],
    }


@pytest.mark.parametrize(
    "action",
    ["respond", "request_information"],
)
def test_approved_decision_generates_reply(
    sample_email,
    action,
):
    decision = DecisionResult(
        recommended_action=action,
        decision_reason="A draft response is appropriate.",
        risk_level="low",
        requires_human_approval=True,
        decision_status="completed",
    )

    with (
        patch(
            "app.agents.nodes.get_gemini_model",
            return_value=FakeGeminiModel(),
        ) as mock_gemini,
        patch(
            "app.agents.decision_engine.evaluate_email_decision",
            return_value=decision,
        ),
    ):
        result = run_email_agent(sample_email)

    assert result["recommended_action"] == action
    assert result["decision_status"] == "completed"
    assert result["draft_reply"]
    assert result["requires_human_approval"] is True
    assert result["processing_status"] == "completed"
    assert mock_gemini.call_count == 2


@pytest.mark.parametrize(
    "action",
    ["escalate", "manual_review"],
)
def test_review_decisions_stop_before_reply_generation(
    sample_email,
    action,
):
    decision = DecisionResult(
        recommended_action=action,
        decision_reason="Human intervention is required.",
        risk_level="high",
        requires_human_approval=True,
        decision_status="completed",
    )

    with (
        patch(
            "app.agents.nodes.get_gemini_model",
            return_value=FakeGeminiModel(),
        ) as mock_gemini,
        patch(
            "app.agents.decision_engine.evaluate_email_decision",
            return_value=decision,
        ),
    ):
        result = run_email_agent(sample_email)

    assert result["recommended_action"] == action
    assert result["decision_status"] == "completed"
    assert result["draft_reply"] == ""
    assert result["requires_human_approval"] is True
    assert result["processing_status"] == "completed"
    assert mock_gemini.call_count == 1


def test_invalid_decision_stops_workflow_safely(sample_email):
    with (
        patch(
            "app.agents.nodes.get_gemini_model",
            return_value=FakeGeminiModel(),
        ),
        patch(
            "app.agents.decision_engine.evaluate_email_decision",
            side_effect=ValueError("Simulated decision failure"),
        ),
    ):
        result = run_email_agent(sample_email)

    assert result["recommended_action"] == "manual_review"
    assert result["decision_status"] == "failed"
    assert result["processing_status"] == "failed"
    assert result["draft_reply"] == ""
    assert result["requires_human_approval"] is True
    assert result["errors"]