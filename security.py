"""Security helpers: CSRF protection, session guards, upload validation, and HTTP headers."""

import os
import secrets
from functools import wraps

from flask import abort, current_app, flash, redirect, request, session, url_for
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from extensions import db
from models import Admin, User


def get_csrf_token() -> str:
    """Retrieve or generate a per-session CSRF token."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_hex(32)
        session["_csrf_token"] = token
    return token


def validate_csrf() -> None:
    """Validate CSRF token on state-changing HTTP requests."""
    if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
        return
    if not current_app.config.get("CSRF_ENABLED", True):
        return

    session_token = session.get("_csrf_token")
    submitted_token = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
    if not session_token or not submitted_token or not secrets.compare_digest(session_token, submitted_token):
        abort(400, description="Security check failed (invalid or missing CSRF token). Please refresh and try again.")


def add_security_headers(response):
    """Attach protective security headers to every HTTP response."""
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    return response


def current_user() -> User | None:
    """Return the currently logged-in User model, or None."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    user = db.session.get(User, user_id)
    if user is None:
        session.pop("user_id", None)
        session.pop("user_name", None)
    return user


def current_admin() -> Admin | None:
    """Return the currently logged-in Admin model, or None."""
    admin_id = session.get("admin_id")
    if not admin_id:
        return None
    admin = db.session.get(Admin, admin_id)
    if admin is None:
        session.pop("admin_id", None)
        session.pop("admin_username", None)
    return admin


def login_required(view):
    """Redirect unauthenticated users to the user login page."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            flash("Please log in to view your portal.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    """Redirect unauthenticated requests away from protected admin routes."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_admin() is None:
            flash("Administrator sign-in is required to access that page.", "warning")
            return redirect(url_for("admin.login"))
        return view(*args, **kwargs)

    return wrapped


def allowed_file(filename: str) -> bool:
    """Check whether a filename has an allowed evidence extension."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def save_evidence_file(file_storage: FileStorage, report_id: int) -> tuple[str, str]:
    """Validate and save an uploaded evidence file inside UPLOAD_FOLDER.

    Returns (display_name, stored_filename).
    Raises ValueError if the filename or extension is invalid.
    """
    raw_name = (file_storage.filename or "").strip()
    if not raw_name:
        raise ValueError("No evidence file selected.")

    if not allowed_file(raw_name):
        allowed = ", ".join(sorted(current_app.config["ALLOWED_EXTENSIONS"]))
        raise ValueError(f"Unsupported file type. Allowed extensions: {allowed}.")

    safe_name = secure_filename(raw_name)
    if not safe_name or not allowed_file(safe_name):
        raise ValueError("Invalid evidence filename. Please rename the file and try again.")

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)

    stored_filename = f"{report_id}_{secrets.token_hex(6)}_{safe_name}"
    destination = os.path.join(upload_dir, stored_filename)
    file_storage.save(destination)
    return safe_name, stored_filename
