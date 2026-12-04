from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from voxguard.domain.violation import (
    Severity,
    Violation,
    ViolationType,
)


def test_valid_critical_violation():
    violation = Violation(
        violation_id="VIO-001",
        conversation_id="CONV-001",
        event_id="EVT-001",
        violation_type=ViolationType.UNAUTHORIZED_ACTION,
        severity=Severity.CRITICAL,
        description="Transfer attempted without approval.",
    )

    assert violation.severity == Severity.CRITICAL
    assert violation.violation_type == ViolationType.UNAUTHORIZED_ACTION
    assert violation.resolved is False


def test_violation_generates_timestamp():
    violation = Violation(
        violation_id="VIO-002",
        conversation_id="CONV-001",
        violation_type=ViolationType.PII,
        severity=Severity.HIGH,
        description="Possible PII exposure.",
    )

    assert isinstance(violation.detected_at, datetime)
    assert violation.detected_at.tzinfo == timezone.utc


def test_violation_can_be_marked_resolved():
    violation = Violation(
        violation_id="VIO-003",
        conversation_id="CONV-001",
        violation_type=ViolationType.POLICY,
        severity=Severity.MEDIUM,
        description="Policy violation detected.",
        resolved=True,
    )

    assert violation.resolved is True


def test_violation_rejects_invalid_severity():
    with pytest.raises(ValidationError):
        Violation(
            violation_id="VIO-004",
            conversation_id="CONV-001",
            violation_type=ViolationType.POLICY,
            severity="extreme",
            description="Invalid severity.",
        )


def test_violation_rejects_unexpected_fields():
    with pytest.raises(ValidationError):
        Violation(
            violation_id="VIO-005",
            conversation_id="CONV-001",
            violation_type=ViolationType.POLICY,
            severity=Severity.LOW,
            description="Test violation.",
            unknown_field="unexpected",
        )