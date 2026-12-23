"""Idempotent database seeding for SHAKTIKAVACH demo & default admin accounts."""

import datetime

from extensions import db
from models import Admin, Complaint, ESCALATED_STATUS, User


def seed_database() -> None:
    """Populate default admin, demo user, and sample complaints if tables are empty."""
    today = datetime.date.today()

    if db.session.execute(db.select(Admin.id)).first() is None:
        admin = Admin(username="admin")
        admin.set_password("admin123")
        db.session.add(admin)

    demo_user = db.session.execute(
        db.select(User).where(User.username == "demo_user")
    ).scalar_one_or_none()
    if demo_user is None and db.session.execute(db.select(User.id)).first() is None:
        demo_user = User(username="demo_user", name="Ananya Rao")
        demo_user.set_password("demo123")
        db.session.add(demo_user)
        db.session.flush()

    if db.session.execute(db.select(Complaint.id)).first() is None:
        sample_complaints = [
            Complaint(
                report_id=48291034,
                user_id=None,
                reporter="Anonymous",
                category="Workplace/College Harassment",
                incident_date=today - datetime.timedelta(days=37),
                location="North Campus Engineering Block B",
                description=(
                    "Repeated intimidating remarks and unfair exclusion during project lab sessions "
                    "over several weeks despite asking the individual to stop."
                ),
                evidence="None",
                evidence_filename=None,
                status="Pending",
                submitted_date=today - datetime.timedelta(days=35),
                escalated=False,
            ),
            Complaint(
                report_id=73920415,
                user_id=demo_user.id if demo_user else None,
                reporter=demo_user.name if demo_user else "Ananya Rao",
                category="Cyber Harassment",
                incident_date=today - datetime.timedelta(days=7),
                location="Instagram & Messaging App",
                description=(
                    "Received threatening direct messages and unsolicited impersonation profiles "
                    "sharing private photos without consent."
                ),
                evidence="DM screenshots & profile handles archive (#REF-204)",
                evidence_filename=None,
                status="Pending",
                submitted_date=today - datetime.timedelta(days=5),
                escalated=False,
            ),
            Complaint(
                report_id=61508293,
                user_id=None,
                reporter="Anonymous",
                category="Verbal Harassment",
                incident_date=today - datetime.timedelta(days=18),
                location="Metro Station Exit Gate 3",
                description=(
                    "Subjected to loud verbal abuse and persistent catcalling while commuting home "
                    "in the evening around 7:30 PM."
                ),
                evidence="None",
                evidence_filename=None,
                status="Under Review",
                submitted_date=today - datetime.timedelta(days=14),
                escalated=False,
            ),
            Complaint(
                report_id=29471850,
                user_id=None,
                reporter="Rohan Verma",
                category="Physical Harassment",
                incident_date=today - datetime.timedelta(days=45),
                location="Main Auditorium Corridor",
                description=(
                    "Individual intentionally blocked the corridor exit and grabbed my shoulder bag "
                    "when I tried to leave the auditorium."
                ),
                evidence="Campus security gate log #412",
                evidence_filename=None,
                status=ESCALATED_STATUS,
                submitted_date=today - datetime.timedelta(days=42),
                escalated=True,
            ),
            Complaint(
                report_id=85039127,
                user_id=None,
                reporter="Anonymous",
                category="Other",
                incident_date=today - datetime.timedelta(days=26),
                location="Hostel Study Lounge",
                description=(
                    "Found repeated hostile anonymous notes left on my desk interfering with my "
                    "ability to use common study spaces safely."
                ),
                evidence="Warden incident memo #19",
                evidence_filename=None,
                status="Resolved",
                submitted_date=today - datetime.timedelta(days=22),
                escalated=False,
            ),
        ]
        db.session.add_all(sample_complaints)

    db.session.commit()
