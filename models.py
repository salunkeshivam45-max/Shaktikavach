"""SQLAlchemy database models and domain constants for SHAKTIKAVACH."""

import datetime
import random
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db

CATEGORIES = [
    "Verbal Harassment",
    "Cyber Harassment",
    "Physical Harassment",
    "Workplace/College Harassment",
    "Other",
]

ADMIN_STATUSES = [
    "Pending",
    "Under Review",
    "Resolved",
    "Rejected",
]

ESCALATED_STATUS = "Escalated to Investigation Team"
CLOSED_STATUSES = {"Resolved", "Rejected"}


def _utc_now_naive() -> datetime.datetime:
    """Return current UTC timestamp without tzinfo for clean SQLite storage."""
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


class User(db.Model):
    """Registered individual reporter account."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now_naive)

    complaints = db.relationship("Complaint", back_populates="user", lazy="dynamic")

    def set_password(self, password: str) -> None:
        """Hash and store a user password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify a plaintext password against the stored hash."""
        return check_password_hash(self.password_hash, password)


class Admin(db.Model):
    """Administrator account for managing complaints and escalations."""

    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password: str) -> None:
        """Hash and store an administrator password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify an administrator password against the stored hash."""
        return check_password_hash(self.password_hash, password)


class Complaint(db.Model):
    """Submitted harassment report record."""

    __tablename__ = "complaints"

    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, unique=True, nullable=False, index=True)
    # Kept NULL for anonymous reports so identity is never linked in the database.
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    reporter = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    incident_date = db.Column(db.Date, nullable=False)
    location = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    evidence = db.Column(db.Text, nullable=False, default="None")
    evidence_filename = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(60), nullable=False, default="Pending")
    submitted_date = db.Column(db.Date, nullable=False, default=datetime.date.today)
    escalated = db.Column(db.Boolean, nullable=False, default=False)

    user = db.relationship("User", back_populates="complaints")

    def days_since_submitted(self, today: datetime.date | None = None) -> int:
        """Calculate elapsed days between submission date and reference date."""
        ref_date = today or datetime.date.today()
        return (ref_date - self.submitted_date).days


def generate_unique_report_id() -> int:
    """Generate a guaranteed-unique 8-digit numeric Report ID."""
    while True:
        candidate = random.randint(10000000, 99999999)
        existing = db.session.execute(
            db.select(Complaint.id).where(Complaint.report_id == candidate)
        ).scalar_one_or_none()
        if existing is None:
            return candidate
