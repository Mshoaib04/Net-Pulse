from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.db.database import Base
from app.db.models import UserRow
from app.main import app
from app.security import hash_password


@pytest.fixture
def auth_client(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'auth.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(database, "SessionLocal", factory)
    monkeypatch.setattr(database, "engine", engine)
    password = "test-" + __import__("secrets").token_urlsafe(16)
    with factory.begin() as session:
        session.add_all([
            UserRow(username="admin", hashed_password=hash_password(password), role="admin"),
            UserRow(username="viewer", hashed_password=hash_password(password), role="viewer"),
            UserRow(username="inactive", hashed_password=hash_password(password), role="viewer", is_active=False),
        ])
    with TestClient(app) as client:
        yield client, factory, password
    app.dependency_overrides.clear()
    engine.dispose()


def login(client, username, password):
    return client.post("/auth/login", json={"username": username, "password": password})


def test_login_and_permissions(auth_client):
    client, _, password = auth_client
    assert client.get("/health").status_code == 200
    assert client.get("/devices").status_code == 401
    for username, candidate in [("admin", "wrong"), ("missing", password), ("inactive", password)]:
        response = login(client, username, candidate)
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid credentials"}
    admin = login(client, "admin", password).json()["access_token"]
    viewer = login(client, "viewer", password).json()["access_token"]
    ah = {"Authorization": f"Bearer {admin}"}
    vh = {"Authorization": f"Bearer {viewer}"}
    profile = client.get("/auth/me", headers=ah)
    assert profile.status_code == 200
    assert profile.json()["role"] == "admin"
    assert profile.json()["created_at"].endswith("Z")
    assert "hashed_password" not in profile.json()
    device = {"device_id": "TEST-1", "name": "Test", "device_type": "router", "ip_address": "192.0.2.1"}
    assert client.post("/devices", json=device, headers=vh).status_code == 403
    assert client.post("/devices", json=device, headers=ah).status_code == 201
    assert client.get("/devices", headers=vh).status_code == 200
    assert client.patch("/devices/TEST-1/status", json={"status": "offline"}, headers=vh).status_code == 403
    assert client.patch("/devices/TEST-1/status", json={"status": "offline"}, headers=ah).status_code == 200
    assert client.get("/alerts", headers=vh).status_code == 200
    assert client.get("/analytics/devices", headers=vh).status_code == 200


def test_invalid_expired_and_deleted_users(auth_client):
    from app.config import JWT_SECRET_KEY

    client, factory, password = auth_client
    token = login(client, "viewer", password).json()["access_token"]
    now = datetime.now(timezone.utc)
    expired = jwt.encode({"sub": "viewer", "iat": now - timedelta(minutes=2), "exp": now - timedelta(minutes=1)}, JWT_SECRET_KEY, algorithm="HS256")
    for candidate in ["invalid", token + "x", expired]:
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {candidate}"})
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
    with factory.begin() as session:
        session.delete(session.scalar(select(UserRow).where(UserRow.username == "viewer")))
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_headers_cors_and_login_validation(auth_client):
    client, _, _ = auth_client
    response = client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    response = client.options("/devices", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "authorization"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    response = client.options("/devices", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in response.headers
    response = client.post("/auth/login", json={"username": "x", "password": ["sensitive"]})
    assert response.status_code == 422
    assert "sensitive" not in response.text


def test_current_user_role_and_active_state_are_rechecked(auth_client):
    client, factory, password = auth_client
    token = login(client, "admin", password).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    with factory.begin() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "admin"))
        user.role = "viewer"
    assert client.get("/auth/me", headers=headers).json()["role"] == "viewer"
    assert client.post("/devices", json={}, headers=headers).status_code == 403
    with factory.begin() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "admin"))
        user.is_active = False
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_user_constraints_and_seed_idempotency(auth_client, monkeypatch, capsys):
    from scripts import seed_users

    _, factory, password = auth_client
    with pytest.raises(IntegrityError), factory.begin() as session:
        session.add(UserRow(username="admin", hashed_password="unused", role="admin"))
        session.flush()
    with pytest.raises(IntegrityError), factory.begin() as session:
        session.add(UserRow(username="invalid-role", hashed_password="unused", role="other"))
        session.flush()
    monkeypatch.setattr(seed_users, "SessionLocal", factory)
    monkeypatch.setattr(seed_users, "engine", factory.kw["bind"])
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", password)
    monkeypatch.setenv("DEMO_VIEWER_PASSWORD", password)
    seed_users.main()
    seed_users.main()
    assert capsys.readouterr().out.count("already exists; skipped") == 4
    with factory() as session:
        assert len(session.scalars(select(UserRow)).all()) == 3
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "short")
    with pytest.raises(SystemExit):
        seed_users.main()


def test_seed_creates_both_users_without_touching_devices(auth_client, monkeypatch):
    from app.db.models import DeviceRow
    from scripts import seed_users

    _, factory, password = auth_client
    with factory.begin() as session:
        for user in session.scalars(select(UserRow)).all():
            session.delete(user)
        session.add(DeviceRow(device_id="keep", name="Keep", device_type="router",
                              ip_address="192.0.2.1", status="online"))
    monkeypatch.setattr(seed_users, "SessionLocal", factory)
    monkeypatch.setattr(seed_users, "engine", factory.kw["bind"])
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", password)
    monkeypatch.setenv("DEMO_VIEWER_PASSWORD", password)
    seed_users.main()
    seed_users.main()
    with factory() as session:
        assert [(user.username, user.role) for user in session.scalars(select(UserRow).order_by(UserRow.username))] == [
            ("admin", "admin"), ("viewer", "viewer"),
        ]
        assert session.get(DeviceRow, "keep").status == "online"
