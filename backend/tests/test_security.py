import pytest
from fastapi import HTTPException, Request, Response
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.api.v1.auth import change_password, logout, register
from app.api.v1.scans import _persist
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import Base
from app.models.user import User
from app.models.scan import Scan
from app.schemas.auth import PasswordChangeRequest, RegisterRequest


def test_password_hash_is_argon2_and_verifies_only_matching_password():
    encoded = hash_password("correct horse battery staple")

    assert encoded.startswith("$argon2id$")
    assert verify_password("correct horse battery staple", encoded) is True
    assert verify_password("incorrect password", encoded) is False


def test_register_creates_argon2_user_and_http_only_session_cookie():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = Session(engine)
    response = Response()
    request = Request({"type": "http", "method": "POST", "path": "/api/v1/auth/register", "headers": [], "query_string": b"", "server": ("test", 80), "client": ("test", 1), "scheme": "http"})
    user = register(RegisterRequest(name="A User", email="a@example.com", password="correct horse battery"), request, response, db)

    assert user.email == "a@example.com"
    assert user.password_hash.startswith("$argon2id$")
    assert "httponly" in response.headers["set-cookie"].lower()
    db.close()


def test_registration_rejects_password_shorter_than_twelve_characters():
    with pytest.raises(ValidationError):
        RegisterRequest(name="A User", email="b@example.com", password="short")


def test_account_data_is_hidden_without_a_session():
    request = Request({"type": "http", "method": "GET", "path": "/api/v1/auth/me", "headers": [], "query_string": b"", "server": ("test", 80), "client": ("test", 1), "scheme": "http"})
    with pytest.raises(HTTPException) as error:
        get_current_user(request, None)
    assert error.value.status_code == 401


def test_password_change_requires_old_password_and_replaces_argon2_hash():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = Session(engine)
    user = User(name="A User", email="password@example.com", password_hash=hash_password("old password long"))
    db.add(user); db.commit()
    response = Response()
    change_password(PasswordChangeRequest(current_password="old password long", new_password="new password long"), response, user, db)

    assert verify_password("new password long", user.password_hash)
    assert user.session_version == 1
    assert response.status_code == 204
    db.close()


def test_logout_revokes_copied_session_tokens():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = Session(engine)
    user = User(name="A User", email="logout@example.com", password_hash=hash_password("a long test password"))
    db.add(user)
    db.commit()
    token = create_access_token(user.id, user.session_version)
    request = Request({"type": "http", "method": "GET", "path": "/api/v1/auth/me", "headers": [(b"cookie", f"scamshield_session={token}".encode())], "query_string": b"", "server": ("test", 80), "client": ("test", 1), "scheme": "http"})

    logout(Response(), user, db)

    with pytest.raises(HTTPException) as error:
        get_current_user(request, db)
    assert error.value.status_code == 401
    db.close()


def test_scan_history_never_persists_literal_indicator_evidence():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = Session(engine)
    user = User(name="A User", email="privacy@example.com", password_hash=hash_password("a long test password"))
    db.add(user)
    db.commit()
    result = {
        "prediction": "phishing_social_engineering",
        "confidence": 0.9,
        "risk_score": 88,
        "risk_level": "critical",
        "indicators": [{"type": "otp_request", "description": "Requests a one-time code.", "evidence": "Secret OTP 739201", "severity": "high"}],
        "recommendations": ["Never share a one-time code."],
        "explanation": "An OTP request was detected.",
        "model_version": "test",
    }

    response = _persist(db, user, "message", b"Secret OTP 739201", result)
    stored = db.get(Scan, response["id"])

    assert response["indicators"][0]["evidence"] == "Secret OTP 739201"
    assert "evidence" not in stored.indicators[0]
    assert "739201" not in repr(stored.indicators)
    db.close()
