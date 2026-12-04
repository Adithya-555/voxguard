"""Conversation evaluation API routes with persistent storage."""

from fastapi import APIRouter, HTTPException

from voxguard.api.schemas import EvaluationRequest, EvaluationResponse
from voxguard.audit.audit_service import AuditRecord, AuditService
from voxguard.audit.fingerprint import calculate_fingerprint
from voxguard.infrastructure.database import SessionLocal
from voxguard.infrastructure.models import AuditRecordModel
from voxguard.infrastructure.repositories import (
    AuditRepository,
    EvaluationRepository,
)
from voxguard.workers.processor import process_conversation

router = APIRouter(prefix="/v1", tags=["Evaluation"])


@router.post("/evaluate", response_model=EvaluationResponse)
def evaluate(request: EvaluationRequest) -> EvaluationResponse:
    """Evaluate a conversation and persist its result and audit trace."""

    audit_service = AuditService()

    try:
        result = process_conversation(
            conversation=request.conversation,
            events=request.events,
            audit_service=audit_service,
            authorization_evidence=request.authorization_evidence,
            human_approval_evidence=request.human_approval_evidence,
        )

        conversation_id = request.conversation.conversation_id
        response_records: list[AuditRecord] = []

        with SessionLocal() as session:
            with session.begin():
                EvaluationRepository.save(session, result)

                previous_records = AuditRepository.get_conversation_records(
                    session,
                    conversation_id,
                )

                sequence = (
                    previous_records[-1].sequence + 1
                    if previous_records
                    else 1
                )

                previous_hash = (
                    previous_records[-1].record_hash
                    if previous_records
                    else "0" * 64
                )

                for memory_record in audit_service.records:
                    details = memory_record.details

                    fingerprint_data = {
                        "sequence": sequence,
                        "conversation_id": conversation_id,
                        "action": memory_record.action,
                        "timestamp": memory_record.timestamp.isoformat(),
                        "details": details,
                    }

                    record_hash = calculate_fingerprint(
                        fingerprint_data,
                        previous_hash,
                    )

                    stored_record = AuditRecordModel(
                        sequence=sequence,
                        conversation_id=conversation_id,
                        action=memory_record.action,
                        timestamp=memory_record.timestamp,
                        details=details,
                        previous_hash=previous_hash,
                        record_hash=record_hash,
                    )

                    AuditRepository.append(session, stored_record)

                    response_records.append(
                        AuditRecord(
                            sequence=sequence,
                            conversation_id=conversation_id,
                            action=memory_record.action,
                            timestamp=memory_record.timestamp,
                            details=details,
                            previous_hash=previous_hash,
                            record_hash=record_hash,
                        )
                    )

                    previous_hash = record_hash
                    sequence += 1

        return EvaluationResponse(
            evaluation=result,
            audit_records=response_records,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Conversation evaluation or persistence failed.",
        ) from exc
