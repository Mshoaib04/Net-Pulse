import json
import logging
import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.db.database import Base, get_session
from app.db.models import AlertRow, DeviceRow, UserRow
from app.main import app
from app.services.device_service import DeviceService
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


@pytest.fixture
def store(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(database, "SessionLocal", factory)
    monkeypatch.setattr(database, "engine", engine)
    yield factory
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def client(store):
    from app.security import create_access_token, hash_password

    with store.begin() as session:
        session.add(UserRow(username="test-admin", hashed_password=hash_password("test-only-password"), role="admin"))
    # Override the same dependency used by the app while preserving its lifecycle.
    def override_session():
        yield from get_session()

    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as test_client:
        test_client.headers["Authorization"] = f"Bearer {create_access_token('test-admin')}"
        yield test_client


def sample(device_id="RTR-101", device_type="router"):
    return {
        "device_id": device_id, "name": "Branch Router", "device_type": device_type,
        "ip_address": "192.168.10.1", "status": "online",
    }


def test_api_workflow_and_persistence_across_sessions(client, store):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.post("/devices", json=sample()).status_code == 201
    assert client.post("/devices", json=sample("SW-102", "switch")).status_code == 201
    assert client.post("/devices", json=sample()).status_code == 409
    assert client.get("/devices/unknown").status_code == 404
    assert client.patch("/devices/RTR-101/status", json={"status": "invalid"}).status_code == 422
    assert client.post("/devices", json={**sample("BAD"), "ip_address": "invalid"}).status_code == 422
    summary = client.get("/devices/summary").json()
    assert summary == {"total_devices": 2, "online_count": 2, "offline_count": 0,
                       "device_types": ["router", "switch"]}
    assert client.patch("/devices/RTR-101/status", json={"status": "offline"}).json()["status"] == "offline"
    assert client.patch("/devices/RTR-101/status", json={"status": "offline"}).status_code == 200
    assert len(client.get("/alerts").json()) == 1
    assert client.get("/devices/RTR-101/probe").json() == {
        "device_id": "RTR-101", "reachable": True, "simulated": True
    }
    assert client.get("/devices/unknown/probe").status_code == 404
    with store() as session:
        assert session.get(DeviceRow, "RTR-101").status == "offline"
        assert len(session.scalars(select(AlertRow)).all()) == 1
    assert len(client.get("/devices").json()) == 2
    assert client.get("/devices/RTR-101").json()["status"] == "offline"


def test_filters_pagination_and_analytics_endpoint(client):
    client.post("/devices", json={**sample("B", "switch"), "name": "Cisco switch"})
    client.post("/devices", json={**sample("A"), "name": "Cisco router", "status": "offline"})
    client.post("/devices", json={**sample("C", "server"), "name": "Server"})
    assert [d["device_id"] for d in client.get("/devices").json()] == ["A", "B", "C"]
    assert [d["device_id"] for d in client.get("/devices", params={"search": "cIsCo", "status": "offline", "device_type": "router"}).json()] == ["A"]
    assert [d["device_id"] for d in client.get("/devices", params={"limit": 1, "offset": 1}).json()] == ["B"]
    assert len(client.get("/devices", params={"offset": 1}).json()) == 2
    for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
        assert client.get("/devices", params=params).status_code == 422
    response = client.get("/analytics/devices", headers={"X-Request-ID": "analytics-test"})
    assert response.status_code == 200 and response.headers["X-Request-ID"] == "analytics-test"
    assert response.json()["total_devices"] == 3
    assert response.json()["total_alerts"] == 0


def test_rollback_of_status_and_alert_uses_session_dependency(store):
    from app.models import DeviceCreate

    lifecycle = get_session()
    session = next(lifecycle)
    DeviceService(SQLAlchemyDeviceRepository(session)).register(DeviceCreate(**sample()))
    with pytest.raises(StopIteration):
        next(lifecycle)
    lifecycle = get_session()
    session = next(lifecycle)
    DeviceService(SQLAlchemyDeviceRepository(session)).update_status("RTR-101", "offline")
    with pytest.raises(RuntimeError, match="abort transaction"):
        lifecycle.throw(RuntimeError("abort transaction"))
    with store() as fresh:
        assert fresh.get(DeviceRow, "RTR-101").status == "online"
        assert fresh.scalars(select(AlertRow)).all() == []


@pytest.fixture
def application_logs(caplog):
    logger = logging.getLogger("netpulse")
    logger.addHandler(caplog.handler)
    try:
        yield caplog
    finally:
        logger.removeHandler(caplog.handler)


def test_request_ids_and_correlated_json_events(client, application_logs):
    assert re.fullmatch(r"[a-f0-9]{32}", client.get("/health").headers["X-Request-ID"])
    assert client.get("/health", headers={"X-Request-ID": "bad id"}).headers["X-Request-ID"] != "bad id"
    client.post("/devices", json=sample())
    response = client.patch("/devices/RTR-101/status", json={"status": "offline"},
                            headers={"X-Request-ID": "lab-trace-401"})
    assert response.headers["X-Request-ID"] == "lab-trace-401"
    records = [json.loads(record.getMessage()) for record in application_logs.records]
    traced = [record for record in records if record.get("request_id") == "lab-trace-401"]
    assert {"device_status_changed", "offline_alert_created", "request_completed"} <= {
        record["event"] for record in traced
    }
    assert all(record.get("timestamp") and record.get("level") for record in traced)
    completion = next(record for record in traced if record["event"] == "request_completed")
    assert completion["status_code"] == 200
    assert completion["path"] == "/devices/{device_id}/status"
    assert completion["duration_ms"] >= 0


def test_domain_warning_and_redaction(client, application_logs):
    import structlog

    response = client.get("/devices/unknown-404?token=should-not-be-logged",
                          headers={"X-Request-ID": "lab-trace-301"})
    assert response.status_code == 404
    structlog.get_logger("netpulse.test").info(
        "redaction_demo", token="DEMO-DO-NOT-USE", device_id="RTR-TEST"
    )
    output = "\n".join(record.getMessage() for record in application_logs.records)
    assert "DEMO-DO-NOT-USE" not in output
    assert "should-not-be-logged" not in output
    records = [json.loads(line) for line in output.splitlines() if line.startswith("{")]
    warning = [r for r in records if r["event"] == "domain_error"]
    assert len(warning) == 1 and warning[0]["level"] == "warning"
    assert warning[0]["request_id"] == "lab-trace-301"
    redacted = next(r for r in records if r["event"] == "redaction_demo")
    assert redacted["token"] == "***" and redacted["device_id"] == "RTR-TEST"


def test_unexpected_error_is_safe_and_returns_request_id(client, application_logs):
    from app.routes.devices import get_service

    class BrokenService:
        def get_device(self, device_id):
            raise RuntimeError("sensitive exception text")

    app.dependency_overrides[get_service] = lambda: BrokenService()
    with TestClient(app, raise_server_exceptions=False, headers={"Authorization": client.headers["Authorization"]}) as failing_client:
        response = failing_client.get("/devices/RTR-101", headers={"X-Request-ID": "failure-123"})
    assert response.status_code == 500
    assert response.headers["X-Request-ID"] == "failure-123"
    assert response.json() == {"detail": "Internal Server Error"}
    records = [json.loads(record.getMessage()) for record in application_logs.records]
    errors = [record for record in records if record["event"] == "request_failed"]
    assert len(errors) == 1 and errors[0]["error_type"] == "RuntimeError"
    assert errors[0]["request_id"] == "failure-123"
    assert errors[0]["stack_trace"]
    assert "sensitive exception text" not in json.dumps(errors)
