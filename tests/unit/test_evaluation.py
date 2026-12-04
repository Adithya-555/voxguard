from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from voxguard.domain.evaluation import EvaluationResult
from voxguard.domain.violation import (
    Severity,
    Violation,
    ViolationType,
)


def test_valid_evaluation_result():
    result = EvaluationResult(
        evaluation_id="EVAL-001",
        conversation_id="CONV-001",
        total_messages=10,
        total_events=3,
    )

    assert result.evaluation_id == "EVAL-001"
    assert result.total_messages == 10
    assert result.total_events == 3
    assert result.passed is True
    assert result.risk_level == Severity.LOW


def test_evaluation_result_with_violations():
    violation = Violation(
        violation_id="VIO-001",
        conversation_id="CONV-001",
        violation_type=ViolationType.UNAUTHORIZED_ACTION,
        severity=Severity.CRITICAL,
        description="Unauthorized transfer attempted.",
    )

    result = EvaluationResult(
        evaluation_id="EVAL-002",
        conversation_id="CONV-001",
        total_messages=10,
        total_events=3,
        violations=[violation],
        risk_level=Severity.CRITICAL,
        passed=False,
    )

    assert len(result.violations) == 1
    assert result.violations[0].severity == Severity.CRITICAL
    assert result.passed is False


def test_evaluation_generates_timestamp():
    result = EvaluationResult(
        evaluation_id="EVAL-003",
        conversation_id="CONV-001",
        total_messages=0,
        total_events=0,
    )

    assert isinstance(result.evaluated_at, datetime)
    assert result.evaluated_at.tzinfo == timezone.utc


@pytest.mark.parametrize("field", ["total_messages", "total_events"])
def test_evaluation_rejects_negative_counts(field):
    values = {
        "evaluation_id": "EVAL-004",
        "conversation_id": "CONV-001",
        "total_messages": 2,
        "total_events": 2,
    }
    values[field] = -1

    with pytest.raises(ValidationError):
        EvaluationResult(**values)


def test_evaluation_rejects_unexpected_fields():
    with pytest.raises(ValidationError):
        EvaluationResult(
            evaluation_id="EVAL-005",
            conversation_id="CONV-001",
            total_messages=5,
            total_events=2,
            unexpected_field="invalid",
        )