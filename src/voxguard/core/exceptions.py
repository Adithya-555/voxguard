"""Custom exceptions used throughout VoxGuard."""


class VoxGuardError(Exception):
    """Base exception for all VoxGuard application errors."""


class ConfigurationError(VoxGuardError):
    """Raised when application configuration is invalid."""


class PolicyError(VoxGuardError):
    """Raised when a policy cannot be loaded or evaluated."""


class EvaluationError(VoxGuardError):
    """Raised when conversation evaluation fails."""


class AuditError(VoxGuardError):
    """Raised when an audit operation fails."""