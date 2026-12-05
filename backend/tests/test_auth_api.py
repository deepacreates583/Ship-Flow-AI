from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database.session import get_db
from app.api.dependencies import get_current_user
from app.core.security import decode_access_token


client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_dependencies():
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def sample_user():
    return SimpleNamespace(
        id=uuid4(),
        full_name="ShipFlow Test User",
        email="shipflow.test@example.com",
        is_active=True,
    )


def test_user_registration_success(sample_user, monkeypatch):
    from app.api import auth

    monkeypatch.setattr(
        auth,
        "register_user",
        lambda db, user_data: sample_user,
    )

    app.dependency_overrides[get_db] = lambda: None

    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "ShipFlow Test User",
            "email": "shipflow.test@example.com",
            "password": "SecurePass@123",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == sample_user.email
    assert "hashed_password" not in response.json()


def test_duplicate_email_rejected(monkeypatch):
    from app.api import auth

    def duplicate_registration(db, user_data):
        raise ValueError("An account with this email already exists.")

    monkeypatch.setattr(auth, "register_user", duplicate_registration)

    app.dependency_overrides[get_db] = lambda: None

    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "ShipFlow Test User",
            "email": "shipflow.test@example.com",
            "password": "SecurePass@123",
        },
    )

    assert response.status_code == 409


def test_user_login_success(sample_user, monkeypatch):
    from app.api import auth

    monkeypatch.setattr(
        auth,
        "authenticate_user",
        lambda db, email, password: sample_user,
    )

    app.dependency_overrides[get_db] = lambda: None

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": sample_user.email,
            "password": "SecurePass@123",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["token_type"] == "bearer"
    assert "access_token" in data

    decoded = decode_access_token(data["access_token"])
    assert decoded["sub"] == str(sample_user.id)


def test_incorrect_login_rejected(monkeypatch):
    from app.api import auth

    monkeypatch.setattr(
        auth,
        "authenticate_user",
        lambda db, email, password: None,
    )

    app.dependency_overrides[get_db] = lambda: None

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "shipflow.test@example.com",
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401


def test_authenticated_user_profile(sample_user):
    app.dependency_overrides[get_current_user] = lambda: sample_user

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 200
    assert response.json()["id"] == str(sample_user.id)
    assert response.json()["email"] == sample_user.email


def test_profile_rejects_missing_token():
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_invalid_registration_data_rejected():
    app.dependency_overrides[get_db] = lambda: None

    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "A",
            "email": "invalid-email",
            "password": "123",
        },
    )

    assert response.status_code == 422

