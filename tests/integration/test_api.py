from fastapi.testclient import TestClient

from voxguard.api.app import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_evaluate_clean_conversation():
    payload = {
        "conversation": {
            "conversation_id": "api-001",
            "agent_id": "support-agent",
            "messages": [],
        },
        "events": [],
    }

    response = client.post("/v1/evaluate", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["evaluation"]["passed"] is True
    assert data["evaluation"]["risk_level"] == "low"
    assert len(data["audit_records"]) == 2


def test_evaluate_unauthorized_refund():
    payload = {
        "conversation": {
            "conversation_id": "api-002",
            "agent_id": "billing-agent",
            "messages": [],
        },
        "events": [
            {
                "event_id": "event-001",
                "conversation_id": "api-002",
                "event_type": "tool_call",
                "actor": "agent",
                "action": "issue_refund",
                "payload": {
                    "tool_call_id": "call-001"
                },
            }
        ],
    }

    response = client.post("/v1/evaluate", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["evaluation"]["passed"] is False
    assert data["evaluation"]["risk_level"] == "critical"
    assert any(
        record["action"] == "violation_detected"
        for record in data["audit_records"]
    )


def test_evaluate_rejects_mismatched_event_conversation():
    payload = {
        "conversation": {
            "conversation_id": "api-003",
            "agent_id": "support-agent",
            "messages": [],
        },
        "events": [
            {
                "event_id": "event-001",
                "conversation_id": "different-conversation",
                "event_type": "message",
                "actor": "agent",
            }
        ],
    }

    response = client.post("/v1/evaluate", json=payload)

    assert response.status_code == 422


def test_evaluate_rejects_unexpected_request_fields():
    payload = {
        "conversation": {
            "conversation_id": "api-004",
            "agent_id": "support-agent",
            "messages": [],
        },
        "events": [],
        "unexpected_field": "not-allowed",
    }

    response = client.post("/v1/evaluate", json=payload)

    assert response.status_code == 422
