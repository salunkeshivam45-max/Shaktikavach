"""Protected administrator login, dashboard, analytics, status updates, and evidence routes."""

import datetime
import math
import os

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)

from extensions import db
from models import ADMIN_STATUSES, Admin, CATEGORIES, Complaint, ESCALATED_STATUS
from security import admin_required, current_admin

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def compute_complaint_statistics(complaints: list[Complaint]) -> dict:
    """Compute KPI metrics and category/status breakdowns matching source logic."""
    total = len(complaints)
    pending = sum(1 for c in complaints if c.status == "Pending")
    escalated_count = sum(1 for c in complaints if c.escalated)
    total_length = sum(len(c.description or "") for c in complaints)
    avg_description_length = math.ceil(total_length / total) if total > 0 else 0

    category_counts = {cat: 0 for cat in CATEGORIES}
    for c in complaints:
        category_counts[c.category] = category_counts.get(c.category, 0) + 1

    status_labels = ADMIN_STATUSES + [ESCALATED_STATUS]
    status_counts = {st: 0 for st in status_labels}
    for c in complaints:
        status_counts[c.status] = status_counts.get(c.status, 0) + 1

    return {
        "total": total,
        "pending": pending,
        "escalated_count": escalated_count,
        "avg_description_length": avg_description_length,
        "category_labels": list(category_counts.keys()),
        "category_values": list(category_counts.values()),
        "status_labels": list(status_counts.keys()),
        "status_values": list(status_counts.values()),
    }


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an administrator."""
    if current_admin() is not None:
        return redirect(url_for("admin.dashboard"))

    username_val = ""

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        username_val = username

        admin = db.session.execute(
            db.select(Admin).where(Admin.username == username)
        ).scalar_one_or_none()

        if admin is None or not admin.check_password(password):
            flash("Invalid admin credentials!", "error")
            return render_template("admin_login.html", username=username_val), 401

        session["admin_id"] = admin.id
        session["admin_username"] = admin.username
        flash("Admin login successful!", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("admin_login.html", username=username_val)


@admin_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """Sign out of the administrator session."""
    session.pop("admin_id", None)
    session.pop("admin_username", None)
    flash("Admin logged out!", "info")
    return redirect(url_for("admin.login"))


@admin_bp.route("/dashboard", methods=["GET"])
@admin_required
def dashboard():
    """Render the administrator dashboard with all complaints, analytics, and escalated view."""
    all_complaints = db.session.execute(
        db.select(Complaint).order_by(Complaint.submitted_date.desc(), Complaint.id.desc())
    ).scalars().all()

    escalated_complaints = [c for c in all_complaints if c.escalated]
    stats = compute_complaint_statistics(all_complaints)
    today = datetime.date.today()

    return render_template(
        "admin_dashboard.html",
        admin=current_admin(),
        complaints=all_complaints,
        escalated_complaints=escalated_complaints,
        stats=stats,
        categories=CATEGORIES,
        admin_statuses=ADMIN_STATUSES,
        today=today,
    )


def _apply_status_update(report_id_raw: str, new_status: str) -> None:
    """Validate and apply an admin status update to a complaint."""
    cleaned = (report_id_raw or "").strip()
    if not cleaned.isdigit():
        flash("Complaint not found!", "error")
        return

    complaint = db.session.execute(
        db.select(Complaint).where(Complaint.report_id == int(cleaned))
    ).scalar_one_or_none()
    if complaint is None:
        flash("Complaint not found!", "error")
        return

    if new_status not in ADMIN_STATUSES:
        flash("Invalid status selected!", "error")
        return

    complaint.status = new_status
    db.session.commit()
    flash(f"Complaint #{complaint.report_id} status updated to {new_status}.", "success")


@admin_bp.route("/complaints/<int:report_id>/status", methods=["POST"])
@admin_required
def update_complaint_status(report_id: int):
    """Update a specific complaint's status from the dashboard table."""
    new_status = request.form.get("status", "").strip()
    _apply_status_update(str(report_id), new_status)
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/update-status", methods=["POST"])
@admin_required
def update_status_by_id():
    """Update complaint status by searching Report ID on the dashboard."""
    report_id_raw = request.form.get("report_id", "").strip()
    new_status = request.form.get("status", "").strip()
    _apply_status_update(report_id_raw, new_status)
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/evidence/<int:report_id>", methods=["GET"])
@admin_required
def download_evidence(report_id: int):
    """Securely serve an uploaded evidence file exclusively to authenticated admins."""
    complaint = db.session.execute(
        db.select(Complaint).where(Complaint.report_id == report_id)
    ).scalar_one_or_none()
    if complaint is None or not complaint.evidence_filename:
        abort(404)

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    file_path = os.path.join(upload_dir, complaint.evidence_filename)
    if not os.path.isfile(file_path):
        abort(404)

    return send_from_directory(
        upload_dir,
        complaint.evidence_filename,
        as_attachment=True,
        download_name=complaint.evidence or complaint.evidence_filename,
    )
