"""Pytest fixtures for isolated SHAKTIKAVACH testing."""

import re

import pytest

from app import create_app
from config import TestingConfig
from extensions import db
from models import Admin, User


@pytest.fixture
def app(tmp_path):
    """Create a fresh Flask app instance backed by a temporary SQLite database and upload dir."""
    db_file = tmp_path / "test_shaktikavach.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    class IsolatedTestConfig(TestingConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_file.as_posix()}"
        UPLOAD_FOLDER = str(upload_dir)

    flask_app = create_app(IsolatedTestConfig)

    with flask_app.app_context():
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Return a Flask test client."""
    return app.test_client()


def extract_csrf(html_bytes: bytes) -> str:
    """Extract the hidden CSRF token from a rendered HTML form."""
    html = html_bytes.decode("utf-8")
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None, "CSRF token input not found in HTML response"
    return match.group(1)


@pytest.fixture
def create_user(app):
    """Factory fixture to insert a User record directly."""

    def _create(username="alice", name="Alice Johnson", password="password123"):
        with app.app_context():
            user = User(username=username, name=name)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            return user.id

    return _create


@pytest.fixture
def create_admin(app):
    """Factory fixture to insert an Admin record directly."""

    def _create(username="admin", password="admin123"):
        with app.app_context():
            admin = Admin(username=username)
            admin.set_password(password)
            db.session.add(admin)
            db.session.commit()
            return admin.id

    return _create
