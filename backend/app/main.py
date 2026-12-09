from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text

from app.core.config import ALLOWED_ORIGINS, API_PREFIX, DATABASE_URL
from app.core.limiter import limiter
from app.database.session import engine
from app.models.scan import Scan  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.feedback import ScanFeedback  # noqa: F401
from app.api.v1.auth import router as auth_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.scans import router as scans_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield


app = FastAPI(title="ScamShield AI API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.include_router(auth_router, prefix=API_PREFIX)
app.include_router(analytics_router, prefix=API_PREFIX)
app.include_router(scans_router, prefix=API_PREFIX)


@app.get(f"{API_PREFIX}/health")
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    db_kind = "sqlite" if DATABASE_URL.startswith("sqlite") else "postgresql"
    return {"status": "ok", "database": db_kind, "version": app.version}
