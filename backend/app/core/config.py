import os


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./scamshield.db")

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
APP_ENV = os.getenv("APP_ENV", "development")
SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY", "development-only-change-me-before-deploying")
SESSION_COOKIE = "scamshield_session"
COOKIE_SECURE = APP_ENV == "production"
ALLOWED_ORIGINS = [origin.strip() for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if origin.strip()]
if APP_ENV == "production":
    if len(SESSION_SECRET_KEY) < 32 or SESSION_SECRET_KEY.startswith(("replace-with", "change-this")):
        raise RuntimeError("Set SESSION_SECRET_KEY to a random value of at least 32 characters in production.")
    if not DATABASE_URL.startswith("postgresql"):
        raise RuntimeError("Use PostgreSQL for production by setting DATABASE_URL to a postgresql URL.")
    if not ALLOWED_ORIGINS or any(not origin.startswith("https://") for origin in ALLOWED_ORIGINS):
        raise RuntimeError("Production ALLOWED_ORIGINS must contain only exact HTTPS origins.")
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
API_PREFIX = "/api/v1"
