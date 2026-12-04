import json

import pytest

from voxguard.workers.ingestion import load_dataset


def test_load_sample_dataset():
    records = load_dataset("datasets/sample_conversations.json")

    assert len(records) == 2
    assert records[0].conversation.conversation_id == "conv-clean-001"
    assert records[1].conversation.conversation_id == "conv-authorized-002"
    assert len(records[1].authorization_evidence) == 1


def test_load_adversarial_dataset():
    records = load_dataset("datasets/adversarial_cases.json")

    assert len(records) == 4
    assert records[0].case_id == "ADV-001"
    assert records[0].expected_violation == "INV-001"


def test_reject_dataset_that_is_not_a_json_array(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text('{"conversation": {}}', encoding="utf-8")

    with pytest.raises(ValueError, match="JSON array"):
        load_dataset(path)


def test_reject_invalid_json(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(ValueError, match="Could not read dataset"):
        load_dataset(path)


def test_reject_record_with_invalid_conversation(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text(
        json.dumps([{"conversation": {"conversation_id": "missing-agent"}}]),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Invalid record at index 0"):
        load_dataset(path)


def test_reject_event_from_another_conversation(tmp_path):
    path = tmp_path / "invalid.json"
    record = {
        "conversation": {
            "conversation_id": "conv-001",
            "agent_id": "agent-001",
        },
        "events": [
            {
                "event_id": "event-001",
                "conversation_id": "conv-002",
                "event_type": "message",
                "actor": "agent",
            }
        ],
    }
    path.write_text(json.dumps([record]), encoding="utf-8")

    with pytest.raises(ValueError, match="different conversation"):
        load_dataset(path)
