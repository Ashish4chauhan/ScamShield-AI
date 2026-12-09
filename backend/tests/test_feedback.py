import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.v1.scans import create_feedback
from app.database.session import Base
from app.models.scan import Scan
from app.models.user import User
from app.schemas.scans import FeedbackRequest


def test_duplicate_feedback_returns_conflict_instead_of_server_error():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = Session(engine)
    user = User(name="Owner", email="feedback@example.com", password_hash="hash")
    db.add(user)
    db.flush()
    scan = Scan(
        user_id=user.id,
        scan_type="message",
        input_hash="a" * 64,
        risk_score=75,
        risk_level="critical",
        model_prediction="spam",
        model_version="test",
        indicators=[],
    )
    db.add(scan)
    db.commit()

    create_feedback(scan.id, FeedbackRequest(verdict="scam"), user, db)
    with pytest.raises(HTTPException) as error:
        create_feedback(scan.id, FeedbackRequest(verdict="safe"), user, db)

    assert error.value.status_code == 409
    db.close()
