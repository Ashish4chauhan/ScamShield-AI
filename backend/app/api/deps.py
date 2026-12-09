from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import ALLOWED_ORIGINS, SESSION_COOKIE
from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.user import User
from app.services.retention import purge_expired_scans


def require_allowed_origin(request: Request):
    origin = request.headers.get("origin")
    if origin not in ALLOWED_ORIGINS:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Request origin is not allowed.")


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(SESSION_COOKIE)
    claims = decode_access_token(token) if token else None
    if not claims:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in to access this resource.")
    user_id, session_version = claims
    user = db.get(User, user_id)
    if not user or not user.is_active or session_version != user.session_version:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in to access this resource.")
    if purge_expired_scans(db, user):
        db.commit()
    return user
