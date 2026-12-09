from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import SESSION_SECRET_KEY

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, encoded: str) -> bool:
    return password_hash.verify(password, encoded)


def create_access_token(user_id: str, session_version: int = 0) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": user_id, "sv": session_version, "iat": now, "exp": now + timedelta(hours=12)}, SESSION_SECRET_KEY, algorithm="HS256")


def decode_access_token(token: str) -> tuple[str, int] | None:
    try:
        payload = jwt.decode(token, SESSION_SECRET_KEY, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        return None
    subject = payload.get("sub")
    session_version = payload.get("sv", 0)
    if not isinstance(subject, str) or not isinstance(session_version, int):
        return None
    return subject, session_version
