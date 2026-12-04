"""Database repositories for VoxGuard persistence."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from voxguard.domain.evaluation import EvaluationResult
from voxguard.infrastructure.models import (
    AuditRecordModel,
    EvaluationRecord,
    ViolationRecord,
)


class EvaluationRepository:
    """Store and retrieve evaluation results."""

    @staticmethod
    def save(
        session: Session,
        result: EvaluationResult,
    ) -> EvaluationRecord:
        """Persist an evaluation and its violations."""

        record = EvaluationRecord(
            id=result.evaluation_id,
            conversation_id=result.conversation_id,
            evaluated_at=result.evaluated_at,
            total_messages=result.total_messages,
            total_events=result.total_events,
            risk_level=result.risk_level.value,
            passed=result.passed,
            violations=[
                ViolationRecord(
                    id=violation.violation_id,
                    conversation_id=violation.conversation_id,
                    event_id=violation.event_id,
                    violation_type=violation.violation_type.value,
                    severity=violation.severity.value,
                    description=violation.description,
                    detected_at=violation.detected_at,
                    resolved=violation.resolved,
                )
                for violation in result.violations
            ],
        )

        session.add(record)
        session.flush()
        return record

    @staticmethod
    def get_by_id(
        session: Session,
        evaluation_id: str,
    ) -> EvaluationRecord | None:
        """Retrieve an evaluation with its violations."""

        statement = (
            select(EvaluationRecord)
            .options(selectinload(EvaluationRecord.violations))
            .where(EvaluationRecord.id == evaluation_id)
        )

        return session.scalar(statement)


class AuditRepository:
    """Store and retrieve hash-linked audit records."""

    @staticmethod
    def append(
        session: Session,
        record: AuditRecordModel,
    ) -> AuditRecordModel:
        """Add an audit record to the current transaction."""

        session.add(record)
        session.flush()
        return record

    @staticmethod
    def get_conversation_records(
        session: Session,
        conversation_id: str,
    ) -> list[AuditRecordModel]:
        """Retrieve audit records in sequence order."""

        statement = (
            select(AuditRecordModel)
            .where(AuditRecordModel.conversation_id == conversation_id)
            .order_by(AuditRecordModel.sequence)
        )

        return list(session.scalars(statement).all())
