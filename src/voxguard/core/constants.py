"""Application-wide constants."""

APP_NAME = "VoxGuard"

# Risk levels
RISK_LOW = "low"
RISK_MEDIUM = "medium"
RISK_HIGH = "high"
RISK_CRITICAL = "critical"

# Violation categories
VIOLATION_POLICY = "policy_violation"
VIOLATION_PII = "pii_exposure"
VIOLATION_UNAUTHORIZED_ACTION = "unauthorized_action"
VIOLATION_TEMPORAL = "temporal_violation"
VIOLATION_UNSUPPORTED_CLAIM = "unsupported_claim"

# Evaluation statuses
STATUS_SAFE = "safe"
STATUS_FLAGGED = "flagged"
STATUS_BLOCKED = "blocked"