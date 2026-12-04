"""Load and validate conversation datasets from JSON files."""

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from voxguard.domain.authorization import (
    AuthorizationEvidence,
    HumanApprovalEvidence,
)
from voxguard.domain.conversation import Conversation
from voxguard.domain.event import Event


class DatasetRecord(BaseModel):
    """One validated conversation record from a dataset."""

    model_config = ConfigDict(extra="forbid")

    conversation: Conversation
    events: list[Event] = Field(default_factory=list)
    authorization_evidence: list[AuthorizationEvidence] = Field(
        default_factory=list
    )
    human_approval_evidence: list[HumanApprovalEvidence] = Field(
        default_factory=list
    )
    case_id: str | None = None
    description: str | None = None
    expected_violation: str | None = None


def load_dataset(file_path: str | Path) -> list[DatasetRecord]:
    """Load and validate all records in a JSON dataset."""

    path = Path(file_path)

    try:
        with path.open("r", encoding="utf-8-sig") as dataset_file:
            raw_data = json.load(dataset_file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read dataset '{path}': {exc}") from exc

    if not isinstance(raw_data, list):
        raise ValueError("Dataset must contain a JSON array of records.")

    records: list[DatasetRecord] = []

    for index, item in enumerate(raw_data):
        try:
            record = DatasetRecord.model_validate(item)

            conversation_id = record.conversation.conversation_id

            if any(
                event.conversation_id != conversation_id
                for event in record.events
            ):
                raise ValueError(
                    "An event belongs to a different conversation."
                )

            if any(
                evidence.conversation_id != conversation_id
                for evidence in record.authorization_evidence
            ):
                raise ValueError(
                    "Authorization evidence belongs to a different conversation."
                )

            if any(
                approval.conversation_id != conversation_id
                for approval in record.human_approval_evidence
            ):
                raise ValueError(
                    "Human approval belongs to a different conversation."
                )

            records.append(record)

        except (ValidationError, ValueError) as exc:
            raise ValueError(
                f"Invalid record at index {index} in '{path}': {exc}"
            ) from exc

    return records
