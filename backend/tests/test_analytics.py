from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.v1.analytics import overview, trends
from app.database.session import Base
from app.models.scan import Scan
from app.models.user import User


def make_db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return Session(engine)


def test_overview_only_counts_the_signed_in_users_scans():
    db = make_db()
    owner = User(name="Owner", email="owner@example.com", password_hash="hash")
    other = User(name="Other", email="other@example.com", password_hash="hash")
    db.add_all([owner, other]); db.flush()
    db.add_all([
        Scan(user_id=owner.id, scan_type="message", input_hash="a" * 64, risk_score=80, risk_level="high", model_prediction="spam", model_version="v1", indicators=[]),
        Scan(user_id=other.id, scan_type="url", input_hash="b" * 64, risk_score=90, risk_level="critical", model_prediction="phishing", model_version="v1", indicators=[]),
    ]); db.commit()

    result = overview(owner, db)

    assert result["total_scans"] == 1
    assert result["message_scans"] == 1
    assert result["url_scans"] == 0
    assert result["high_risk"] == 1
    db.close()


def test_trends_returns_an_empty_series_for_a_new_user():
    db = make_db()
    owner = User(name="Owner", email="trend@example.com", password_hash="hash")
    db.add(owner); db.commit()

    result = trends(30, owner, db)

    assert result == {"days": 30, "points": []}
    db.close()
