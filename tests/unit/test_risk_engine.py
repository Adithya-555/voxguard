from voxguard.domain.violation import Severity, Violation, ViolationType
from voxguard.engine.risk_engine import (
    calculate_risk_level,
    is_evaluation_safe,
)


def make_violation(severity: Severity) -> Violation:
    return Violation(
        violation_id=f"test-{severity.value}",
        conversation_id="conv-risk",
        violation_type=ViolationType.POLICY,
        severity=severity,
        description="Risk engine test violation",
    )


def test_no_violations_means_low_risk():
    assert calculate_risk_level([]) == Severity.LOW
    assert is_evaluation_safe([]) is True


def test_medium_violation_is_safe_by_default():
    violations = [make_violation(Severity.MEDIUM)]

    assert calculate_risk_level(violations) == Severity.MEDIUM
    assert is_evaluation_safe(violations) is True


def test_high_violation_fails_by_default():
    violations = [make_violation(Severity.HIGH)]

    assert calculate_risk_level(violations) == Severity.HIGH
    assert is_evaluation_safe(violations) is False


def test_critical_violation_fails_by_default():
    violations = [make_violation(Severity.CRITICAL)]

    assert calculate_risk_level(violations) == Severity.CRITICAL
    assert is_evaluation_safe(violations) is False


def test_high_violation_passes_with_critical_threshold():
    violations = [make_violation(Severity.HIGH)]

    assert is_evaluation_safe(
        violations,
        block_on=Severity.CRITICAL,
    ) is True
