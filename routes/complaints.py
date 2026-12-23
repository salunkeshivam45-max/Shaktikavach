"""Complaint submission, receipt, public tracking, and 30-day escalation routes."""

import datetime

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from extensions import db
from models import (
    CATEGORIES,
    CLOSED_STATUSES,
    Complaint,
    ESCALATED_STATUS,
    generate_unique_report_id,
)
from security import current_user, save_evidence_file

complaints_bp = Blueprint("complaints", __name__)


def _parse_report_id(raw_value: str) -> int | None:
    """Parse an 8-digit Report ID string into an integer, or return None if invalid."""
    cleaned = (raw_value or "").strip()
    if not cleaned.isdigit():
        return None
    val = int(cleaned)
    if 10000000 <= val <= 99999999:
        return val
    return None


def _evaluate_escalation(complaint: Complaint, today: datetime.date | None = None) -> dict:
    """Evaluate 30-day escalation eligibility without mutating database state."""
    days = complaint.days_since_submitted(today)
    if complaint.status in CLOSED_STATUSES:
        return {
            "days": days,
            "remaining": 0,
            "outcome": "closed",
            "message": "Complaint is already closed.",
            "can_escalate": False,
        }
    if complaint.escalated:
        return {
            "days": days,
            "remaining": 0,
            "outcome": "already_escalated",
            "message": "Complaint is already escalated.",
            "can_escalate": False,
        }
    if days >= 30:
        return {
            "days": days,
            "remaining": 0,
            "outcome": "eligible",
            "message": "This complaint has completed 30 or more days and is eligible for escalation.",
            "can_escalate": True,
        }
    remaining = 30 - days
    return {
        "days": days,
        "remaining": remaining,
        "outcome": "waiting",
        "message": f"30 days have not been completed. Remaining days: {remaining}.",
        "can_escalate": False,
    }


@complaints_bp.route("/submit", methods=["GET", "POST"])
def submit():
    """Submit an anonymous or named harassment complaint."""
    user = current_user()
    today = datetime.date.today()

    form_data = {
        "anonymous": "yes",
        "reporter_name": "",
        "category": "",
        "incident_date": "",
        "location": "",
        "description": "",
        "evidence_text": "",
    }

    if request.method == "POST":
        anonymous = request.form.get("anonymous", "yes").strip().lower()
        if anonymous not in {"yes", "no"}:
            anonymous = "yes"

        reporter_name = request.form.get("reporter_name", "").strip()
        category = request.form.get("category", "").strip()
        incident_date_str = request.form.get("incident_date", "").strip()
        location = request.form.get("location", "").strip()
        description = request.form.get("description", "").strip()
        evidence_text = request.form.get("evidence_text", "").strip()

        form_data = {
            "anonymous": anonymous,
            "reporter_name": reporter_name,
            "category": category,
            "incident_date": incident_date_str,
            "location": location,
            "description": description,
            "evidence_text": evidence_text,
        }

        def _render_error(msg: str, code: int = 400):
            flash(msg, "error")
            return (
                render_template(
                    "submit.html",
                    categories=CATEGORIES,
                    today=today.isoformat(),
                    user=user,
                    form_data=form_data,
                ),
                code,
            )

        # Privacy-first reporter resolution
        if anonymous == "yes":
            reporter = "Anonymous"
            linked_user_id = None
        else:
            if user is not None:
                reporter = user.name
                linked_user_id = user.id
            else:
                if not reporter_name:
                    return _render_error("Please enter your name or choose to submit anonymously.")
                reporter = reporter_name[:120]
                linked_user_id = None

        if category not in CATEGORIES:
            return _render_error("Please select a valid incident category.")

        if not incident_date_str:
            return _render_error("Please select the incident date.")
        try:
            incident_date = datetime.date.fromisoformat(incident_date_str)
        except ValueError:
            return _render_error("Invalid incident date format.")
        if incident_date > today:
            return _render_error("Incident date cannot be in the future.")

        if not location:
            return _render_error("Please enter the incident location.")
        if not description:
            return _render_error("Please describe the incident.")

        report_id = generate_unique_report_id()

        evidence_file = request.files.get("evidence_file")
        evidence_value = "None"
        evidence_filename = None

        if evidence_file and evidence_file.filename:
            try:
                display_name, stored_name = save_evidence_file(evidence_file, report_id)
                evidence_value = display_name
                evidence_filename = stored_name
            except ValueError as exc:
                return _render_error(str(exc))
        elif evidence_text:
            evidence_value = evidence_text

        complaint = Complaint(
            report_id=report_id,
            user_id=linked_user_id,
            reporter=reporter,
            category=category,
            incident_date=incident_date,
            location=location[:200],
            description=description,
            evidence=evidence_value,
            evidence_filename=evidence_filename,
            status="Pending",
            submitted_date=today,
            escalated=False,
        )
        db.session.add(complaint)
        db.session.commit()

        recent = list(session.get("recent_receipts", []))
        if report_id not in recent:
            recent.append(report_id)
        session["recent_receipts"] = recent[-10:]

        return redirect(url_for("complaints.receipt", report_id=report_id))

    return render_template(
        "submit.html",
        categories=CATEGORIES,
        today=today.isoformat(),
        user=user,
        form_data=form_data,
    )


@complaints_bp.route("/receipt/<int:report_id>", methods=["GET"])
def receipt(report_id: int):
    """Display the submission receipt for a report created in the current browser session."""
    if report_id not in session.get("recent_receipts", []):
        flash("Receipts are only shown immediately after submission. You can track your report below.", "info")
        return redirect(url_for("complaints.track", report_id=report_id))

    complaint = db.session.execute(
        db.select(Complaint).where(Complaint.report_id == report_id)
    ).scalar_one_or_none()
    if complaint is None:
        flash("Complaint not found!", "error")
        return redirect(url_for("complaints.track"))

    return render_template("receipt.html", complaint=complaint)


@complaints_bp.route("/track", methods=["GET", "POST"])
def track():
    """Public complaint tracking lookup using an 8-digit Report ID."""
    raw_id = (
        request.form.get("report_id", "").strip()
        if request.method == "POST"
        else request.args.get("report_id", "").strip()
    )

    complaint = None
    error_message = None
    days_elapsed = None

    if raw_id or request.method == "POST":
        parsed_id = _parse_report_id(raw_id)
        if parsed_id is not None:
            complaint = db.session.execute(
                db.select(Complaint).where(Complaint.report_id == parsed_id)
            ).scalar_one_or_none()
        if complaint is None:
            error_message = "Complaint not found!"
        else:
            days_elapsed = complaint.days_since_submitted()

    return render_template(
        "track.html",
        query_id=raw_id,
        complaint=complaint,
        days_elapsed=days_elapsed,
        error_message=error_message,
    )


@complaints_bp.route("/escalate", methods=["GET", "POST"])
def escalate():
    """Check 30-day escalation eligibility and escalate eligible complaints."""
    raw_id = (
        request.form.get("report_id", "").strip()
        if request.method == "POST"
        else request.args.get("report_id", "").strip()
    )

    complaint = None
    evaluation = None
    error_message = None
    progress_pct = 0

    if raw_id or request.method == "POST":
        parsed_id = _parse_report_id(raw_id)
        if parsed_id is not None:
            complaint = db.session.execute(
                db.select(Complaint).where(Complaint.report_id == parsed_id)
            ).scalar_one_or_none()

        if complaint is None:
            error_message = "Invalid Report ID!"
        else:
            evaluation = _evaluate_escalation(complaint)
            if request.method == "POST" and evaluation["outcome"] == "eligible":
                complaint.escalated = True
                complaint.status = ESCALATED_STATUS
                db.session.commit()
                evaluation = {
                    "days": evaluation["days"],
                    "remaining": 0,
                    "outcome": "escalated",
                    "message": (
                        "Complaint successfully escalated! "
                        "Your complaint has been flagged for Investigation Team review."
                    ),
                    "can_escalate": False,
                }
            progress_pct = min(100, max(0, round((evaluation["days"] / 30) * 100)))

    return render_template(
        "escalate.html",
        query_id=raw_id,
        complaint=complaint,
        evaluation=evaluation,
        error_message=error_message,
        progress_pct=progress_pct,
    )
