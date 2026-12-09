from datetime import datetime, timedelta, timezone

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.scan import Scan
from app.models.user import User


def purge_expired_scans(db: Session, user: User) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=user.scan_retention_days)
    result = db.execute(delete(Scan).where(Scan.user_id == user.id, Scan.created_at < cutoff))
    return result.rowcount or 0
