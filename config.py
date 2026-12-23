"""Application configuration classes for SHAKTIKAVACH."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _normalize_database_url(url: str | None) -> str | None:
    """Normalize legacy postgres:// URLs for SQLAlchemy 2.x compatibility."""
    if url and url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


class Config:
    """Default configuration with local SQLite storage and secure defaults."""

    IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))

    _default_db_path = (
        Path("/tmp/shaktikavach.db") if IS_VERCEL else (BASE_DIR / "instance" / "shaktikavach.db")
    )
    _default_upload_dir = (
        Path("/tmp/shaktikavach_uploads") if IS_VERCEL else (BASE_DIR / "uploads")
    )

    SECRET_KEY = os.environ.get("SECRET_KEY") or "shaktikavach-dev-secret-key-change-in-production"
    SQLALCHEMY_DATABASE_URI = _normalize_database_url(os.environ.get("DATABASE_URL")) or (
        f"sqlite:///{_default_db_path.as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER") or str(_default_upload_dir)
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB limit
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "pdf", "doc", "docx", "txt"}

    CSRF_ENABLED = True
    SEED_ON_STARTUP = True

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class TestingConfig(Config):
    """Isolated configuration for automated pytest runs."""

    IS_VERCEL = False
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SEED_ON_STARTUP = False
    SECRET_KEY = "test-secret-key"
