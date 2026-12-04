import pytest

from voxguard.core.exceptions import (
    AuditError,
    EvaluationError,
    PolicyError,
    VoxGuardError,
)


def test_custom_exceptions_inherit_from_base():
    assert issubclass(PolicyError, VoxGuardError)
    assert issubclass(EvaluationError, VoxGuardError)
    assert issubclass(AuditError, VoxGuardError)


def test_policy_error_can_be_raised():
    with pytest.raises(PolicyError):
        raise PolicyError("Invalid policy configuration")


def test_evaluation_error_can_be_caught_by_base_exception():
    with pytest.raises(VoxGuardError):
        raise EvaluationError("Evaluation failed")