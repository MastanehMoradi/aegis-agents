from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from aegis.api.app import create_app
from aegis.bootstrap import build_container

OPERATOR = {"X-Tenant-ID": "acme", "X-User-ID": "alice", "X-Roles": "incident_operator"}
APPROVER = {"X-Tenant-ID": "acme", "X-User-ID": "bob", "X-Roles": "incident_approver"}


@pytest.fixture
def container(settings):
    container = build_container(settings)
    yield container
    container.memory.close()


@pytest.fixture
def client(container):
    with TestClient(create_app(container=container)) as client:
        yield client


def create_incident(client, incident_id="INC-7"):
    return client.post(
        "/incidents",
        headers=OPERATOR,
        json={
            "incident_id": incident_id,
            "service_name": "payment-service",
            "severity": "high",
            "description": "Payments failing with HTTP 500",
        },
    )


def test_health(client):
    body = client.get("/health").json()

    assert body["status"] == "ok"
    assert body["offline"] is True


def test_demo_page_is_served(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Aegis" in response.text


def test_investigation_approval_flow(client):
    assert create_incident(client).status_code == 201

    job = client.post("/incidents/INC-7/investigations", headers=OPERATOR)
    assert job.status_code == 202

    # Background tasks run before TestClient returns.
    job = client.get(f"/jobs/{job.json()['job_id']}", headers=OPERATOR).json()
    assert job["status"] == "awaiting_approval"
    assert job["summary"]["diagnosis"]["category"] == "database_connection_pool_exhaustion"

    self_approval = client.post(
        f"/approvals/{job['approval_id']}/decision",
        headers={**OPERATOR, "X-Roles": "incident_operator,incident_approver"},
        json={"approved": True},
    )
    assert self_approval.status_code == 403

    decision = client.post(
        f"/approvals/{job['approval_id']}/decision", headers=APPROVER, json={"approved": True}
    )
    assert decision.status_code == 200
    assert decision.json()["status"] == "APPROVED"

    job = client.get(f"/jobs/{job['job_id']}", headers=OPERATOR).json()
    assert job["status"] == "completed"
    assert {r["tool_name"] for r in job["summary"]["action_results"]} == {
        "get_service_health",
        "rollback_deployment",
    }

    repeat = client.post(f"/approvals/{job['approval_id']}/decision", headers=APPROVER, json={"approved": True})
    assert repeat.status_code == 409


def test_expired_approval_finishes_the_job_as_rejected(client, container):
    container.approvals._ttl = timedelta(seconds=-1)
    create_incident(client)
    job = client.post("/incidents/INC-7/investigations", headers=OPERATOR).json()
    job = client.get(f"/jobs/{job['job_id']}", headers=OPERATOR).json()
    assert job["status"] == "awaiting_approval"

    decision = client.post(
        f"/approvals/{job['approval_id']}/decision", headers=APPROVER, json={"approved": True}
    )

    assert decision.status_code == 409
    job = client.get(f"/jobs/{job['job_id']}", headers=OPERATOR).json()
    assert job["status"] == "rejected"
    assert job["summary"]["action_results"] == []


def test_tenants_are_isolated(client):
    create_incident(client)
    other = {**OPERATOR, "X-Tenant-ID": "globex"}

    assert client.get("/incidents/INC-7", headers=other).status_code == 404
    assert client.post("/incidents/INC-7/investigations", headers=other).status_code == 404


def test_roles_are_required(client):
    viewer = {**OPERATOR, "X-Roles": "incident_viewer"}

    assert create_incident(client).status_code == 201
    assert client.post("/incidents/INC-7/investigations", headers=viewer).status_code == 403
    assert client.get("/incidents/INC-7", headers={**OPERATOR, "X-Roles": ""}).status_code == 403
    assert create_incident(client).status_code == 409
