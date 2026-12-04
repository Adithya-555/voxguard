"""Deterministic risk classification for conversation evaluations."""

from collections.abc import Sequence

from voxguard.domain.violation import Severity, Violation


def calculate_risk_level(violations: Sequence[Violation]) -> Severity:
    """Return the highest severity among detected violations.

    An evaluation with no violations is classified as low risk.
    """
    if not violations:
        return Severity.LOW

    severity_order = {
        Severity.LOW: 1,
        Severity.MEDIUM: 2,
        Severity.HIGH: 3,
        Severity.CRITICAL: 4,
    }

    return max(violations, key=lambda item: severity_order[item.severity]).severity


def is_evaluation_safe(
    violations: Sequence[Violation],
    block_on: Severity = Severity.HIGH,
) -> bool:
    """Return False when any violation meets or exceeds the blocking threshold."""
    severity_order = {
        Severity.LOW: 1,
        Severity.MEDIUM: 2,
        Severity.HIGH: 3,
        Severity.CRITICAL: 4,
    }

    threshold = severity_order[block_on]

    return all(
        severity_order[violation.severity] < threshold
        for violation in violations
    )
