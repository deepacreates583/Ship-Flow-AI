import pytest

from app.agents.decision_engine import (
    DecisionContext,
    calculate_risk_level,
    make_decision,
    evaluate_email_decision,
    evaluate_decision_node,
)


def create_context(**overrides):
    data = {
        "category": "general_inquiry",
        "confidence_score": 0.95,
        "priority": "low",
        "priority_score": 10,
        "sentiment": "neutral",
        "missing_information": [],
    }
    data.update(overrides)
    return DecisionContext(**data)


# 1. RISK CALCULATION

def test_critical_priority_produces_critical_risk():
    context = create_context(priority="critical")
    assert calculate_risk_level(context) == "critical"


def test_sensitive_category_produces_high_risk():
    context = create_context(category="refund_request")
    assert calculate_risk_level(context) == "high"


def test_delivery_issue_produces_medium_risk():
    context = create_context(category="delivery_issue")
    assert calculate_risk_level(context) == "medium"


def test_general_inquiry_produces_low_risk():
    context = create_context()
    assert calculate_risk_level(context) == "low"


# 2. BUSINESS DECISION RULES

def test_critical_email_is_escalated():
    result = make_decision(
        create_context(priority="critical")
    )
    assert result.recommended_action == "escalate"
    assert result.risk_level == "critical"


def test_low_confidence_requires_manual_review():
    result = make_decision(
        create_context(confidence_score=0.50)
    )
    assert result.recommended_action == "manual_review"


def test_sensitive_email_requires_manual_review():
    result = make_decision(
        create_context(category="refund_request")
    )
    assert result.recommended_action == "manual_review"


def test_negative_customer_complaint_is_escalated():
    result = make_decision(
        create_context(
            category="customer_complaint",
            sentiment="negative",
        )
    )
    assert result.recommended_action == "escalate"


def test_missing_information_requests_clarification():
    result = make_decision(
        create_context(
            missing_information=["Order ID"]
        )
    )
    assert result.recommended_action == "request_information"


def test_normal_email_is_approved_for_response():
    result = make_decision(create_context())

    assert result.recommended_action == "respond"
    assert result.decision_status == "completed"
    assert result.requires_human_approval is True


# 3. FAILURE HANDLING

def test_invalid_email_intelligence_fails_safely():
    result = evaluate_email_decision({})

    assert result.recommended_action == "manual_review"
    assert result.decision_status == "failed"
    assert result.requires_human_approval is True


def test_unexpected_decision_error_fails_safely(monkeypatch):
    def simulate_failure(state):
        raise RuntimeError("Simulated decision failure")

    monkeypatch.setattr(
        "app.agents.decision_engine.evaluate_email_decision",
        simulate_failure,
    )

    result = evaluate_decision_node({"errors": []})

    assert result["recommended_action"] == "manual_review"
    assert result["decision_status"] == "failed"
    assert result["processing_status"] == "failed"
    assert result["draft_reply"] == ""
    assert result["requires_human_approval"] is True
    assert result["errors"]