"""SQLAlchemy models for persistent VoxGuard records."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from voxguard.infrastructure.database import Base


class EvaluationRecord(Base):
    """Persisted conversation evaluation."""

    __tablename__ = "evaluations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    conversation_id: Mapped[str] = mapped_column(String(255), index=True)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    total_messages: Mapped[int] = mapped_column(Integer)
    total_events: Mapped[int] = mapped_column(Integer)
    risk_level: Mapped[str] = mapped_column(String(20))
    passed: Mapped[bool] = mapped_column(Boolean)

    violations: Mapped[list["ViolationRecord"]] = relationship(
        back_populates="evaluation",
        cascade="all, delete-orphan",
    )


class ViolationRecord(Base):
    """Persisted safety violation."""

    __tablename__ = "violations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    evaluation_id: Mapped[str] = mapped_column(
        ForeignKey("evaluations.id", ondelete="CASCADE"),
        index=True,
    )
    conversation_id: Mapped[str] = mapped_column(String(255), index=True)
    event_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    violation_type: Mapped[str] = mapped_column(String(50))
    severity: Mapped[str] = mapped_column(String(20))
    description: Mapped[str] = mapped_column(Text)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)

    evaluation: Mapped["EvaluationRecord"] = relationship(
        back_populates="violations"
    )


class AuditRecordModel(Base):
    """Persisted hash-linked audit record."""

    __tablename__ = "audit_records"
    __table_args__ = (
        UniqueConstraint(
            "conversation_id",
            "sequence",
            name="uq_audit_conversation_sequence",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sequence: Mapped[int] = mapped_column(Integer)
    conversation_id: Mapped[str] = mapped_column(String(255), index=True)
    action: Mapped[str] = mapped_column(String(100))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    details: Mapped[dict[str, Any]] = mapped_column(JSON)
    previous_hash: Mapped[str] = mapped_column(String(64))
    record_hash: Mapped[str] = mapped_column(String(64), unique=True)
