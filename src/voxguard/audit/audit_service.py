"""In-memory audit record creation and integrity verification."""

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from voxguard.audit.fingerprint import (
    GENESIS_HASH,
    calculate_fingerprint,
)


class AuditRecord(BaseModel):
    """One hash-linked audit record."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    sequence: int = Field(ge=1)
    conversation_id: str
    action: str
    timestamp: datetime
    details: dict[str, Any] = Field(default_factory=dict)
    previous_hash: str
    record_hash: str


class AuditService:
    """Create and verify an in-memory chain of audit records."""

    def __init__(self) -> None:
        self._records: list[AuditRecord] = []

    @property
    def records(self) -> tuple[AuditRecord, ...]:
        """Return a read-only view of the stored records."""
        return tuple(self._records)

    def append(
        self,
        conversation_id: str,
        action: str,
        details: dict[str, Any] | None = None,
    ) -> AuditRecord:
        """Append a new record linked to the previous record."""

        if not conversation_id.strip():
            raise ValueError("conversation_id cannot be empty.")

        if not action.strip():
            raise ValueError("action cannot be empty.")

        previous_hash = (
            self._records[-1].record_hash
            if self._records
            else GENESIS_HASH
        )

        timestamp = datetime.now(UTC)
        record_details = details or {}

        fingerprint_data = {
            "sequence": len(self._records) + 1,
            "conversation_id": conversation_id,
            "action": action,
            "timestamp": timestamp.isoformat(),
            "details": record_details,
        }

        record_hash = calculate_fingerprint(
            fingerprint_data,
            previous_hash,
        )

        record = AuditRecord(
            sequence=len(self._records) + 1,
            conversation_id=conversation_id,
            action=action,
            timestamp=timestamp,
            details=record_details,
            previous_hash=previous_hash,
            record_hash=record_hash,
        )

        self._records.append(record)

        return record

    def verify_integrity(self) -> bool:
        """Verify every record and its connection to the previous record."""

        previous_hash = GENESIS_HASH

        for expected_sequence, record in enumerate(
            self._records,
            start=1,
        ):
            if record.sequence != expected_sequence:
                return False

            if record.previous_hash != previous_hash:
                return False

            fingerprint_data = {
                "sequence": record.sequence,
                "conversation_id": record.conversation_id,
                "action": record.action,
                "timestamp": record.timestamp.isoformat(),
                "details": record.details,
            }

            expected_hash = calculate_fingerprint(
                fingerprint_data,
                previous_hash,
            )

            if record.record_hash != expected_hash:
                return False

            previous_hash = record.record_hash

        return True
