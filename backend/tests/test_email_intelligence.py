import pytest
from pydantic import ValidationError

from app.schemas.email_intelligence import EmailIntelligenceResult


def valid_email_intelligence():
    return {
        "category": "delivery_issue",
        "confidence_score": 0.95,
        "summary": "Customer reports delayed delivery.",
        "priority": "high",
        "priority_score": 80,
        "sentiment": "negative",
        "urgency_reason": "Customer reports a delivery delay.",
        "extracted_entities": {
            "order_id": "ORD-12345"
        },
        "missing_information": [
            "Expected delivery date"
        ],
    }


def test_valid_email_intelligence():
    result = EmailIntelligenceResult(
        **valid_email_intelligence()
    )

    assert result.category == "delivery_issue"
    assert result.confidence_score == 0.95
    assert result.priority == "high"
    assert result.priority_score == 80


def test_invalid_category_is_rejected():
    data = valid_email_intelligence()
    data["category"] = "invalid_category"

    with pytest.raises(ValidationError):
        EmailIntelligenceResult(**data)


def test_confidence_score_out_of_range_is_rejected():
    data = valid_email_intelligence()
    data["confidence_score"] = 1.5

    with pytest.raises(ValidationError):
        EmailIntelligenceResult(**data)


def test_priority_score_out_of_range_is_rejected():
    data = valid_email_intelligence()
    data["priority_score"] = 120

    with pytest.raises(ValidationError):
        EmailIntelligenceResult(**data)


def test_empty_summary_is_rejected():
    data = valid_email_intelligence()
    data["summary"] = ""

    with pytest.raises(ValidationError):
        EmailIntelligenceResult(**data)


def test_unexpected_fields_are_rejected():
    data = valid_email_intelligence()
    data["invented_customer_name"] = "John"

    with pytest.raises(ValidationError):
        EmailIntelligenceResult(**data)


def test_whitespace_only_summary_is_rejected():
    data = valid_email_intelligence()
    data["summary"] = "   "

    with pytest.raises(ValidationError):
        EmailIntelligenceResult(**data)


def test_empty_entity_name_is_rejected():
    data = valid_email_intelligence()
    data["extracted_entities"] = {"": "ORD-123"}

    with pytest.raises(ValidationError):
        EmailIntelligenceResult(**data)


def test_empty_entity_value_is_rejected():
    data = valid_email_intelligence()
    data["extracted_entities"] = {"order_id": "   "}

    with pytest.raises(ValidationError):
        EmailIntelligenceResult(**data)


def test_blank_missing_information_is_rejected():
    data = valid_email_intelligence()
    data["missing_information"] = ["   "]

    with pytest.raises(ValidationError):
        EmailIntelligenceResult(**data)