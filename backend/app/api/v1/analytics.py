from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.scan import Scan
from app.models.user import User

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview")
def overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    filters = Scan.user_id == user.id
    total = db.scalar(select(func.count(Scan.id)).where(filters)) or 0
    types = {name: db.scalar(select(func.count(Scan.id)).where(filters, Scan.scan_type == name)) or 0 for name in ("message", "url", "screenshot")}
    risks = {name: db.scalar(select(func.count(Scan.id)).where(filters, Scan.risk_level == name)) or 0 for name in ("low", "medium", "high", "critical")}
    return {
        "total_scans": total,
        "message_scans": types["message"],
        "url_scans": types["url"],
        "screenshot_scans": types["screenshot"],
        "high_risk": risks["high"] + risks["critical"],
        "risk_distribution": risks,
    }


@router.get("/trends")
def trends(days: int = Query(default=30, ge=7, le=365), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start = datetime.now(timezone.utc) - timedelta(days=days)
    day_expr = func.date(Scan.created_at)
    rows = db.execute(
        select(day_expr.label("date"), func.count(Scan.id).label("total"), func.sum(case((Scan.risk_level.in_(["high", "critical"]), 1), else_=0)).label("high_risk"))
        .where(Scan.user_id == user.id, Scan.created_at >= start)
        .group_by(day_expr)
        .order_by(day_expr)
    ).all()
    return {"days": days, "points": [{"date": str(row.date), "total": row.total, "high_risk": row.high_risk or 0} for row in rows]}
