from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database.session import Base
from app.models.scan import Scan
from app.models.user import User
from app.services.retention import purge_expired_scans


def test_retention_purges_only_expired_scans_for_the_selected_user():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = Session(engine)
    owner = User(name="Owner", email="retention@example.com", password_hash="hash", scan_retention_days=7)
    other = User(name="Other", email="other-retention@example.com", password_hash="hash", scan_retention_days=7)
    db.add_all([owner, other]); db.flush()
    expired = datetime.now(timezone.utc) - timedelta(days=8)
    recent = datetime.now(timezone.utc) - timedelta(days=2)
    db.add_all([
        Scan(user_id=owner.id, scan_type="message", input_hash="a" * 64, risk_score=10, risk_level="low", model_prediction="ham", model_version="v1", indicators=[], created_at=expired),
        Scan(user_id=owner.id, scan_type="url", input_hash="b" * 64, risk_score=15, risk_level="low", model_prediction="legitimate", model_version="v1", indicators=[], created_at=recent),
        Scan(user_id=other.id, scan_type="url", input_hash="c" * 64, risk_score=90, risk_level="critical", model_prediction="phishing", model_version="v1", indicators=[], created_at=expired),
    ]); db.commit()

    assert purge_expired_scans(db, owner) == 1
    db.commit()
    remaining = db.query(Scan).all()
    assert len(remaining) == 2
    assert all(scan.user_id != owner.id or scan.input_hash == "b" * 64 for scan in remaining)
    db.close()
