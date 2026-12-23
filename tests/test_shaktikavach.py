"""Automated unit and integration test suite for SHAKTIKAVACH."""

import datetime
import io
import math

from api.index import app as vercel_app
from config import _normalize_database_url
from extensions import db
from models import Admin, Complaint, ESCALATED_STATUS, User, generate_unique_report_id
from routes.admin import compute_complaint_statistics
from seed import seed_database
from tests.conftest import extract_csrf


def _register_user(client, username, name, password, confirm_password=None):
    token = extract_csrf(client.get("/register").data)
    return client.post(
        "/register",
        data={
            "csrf_token": token,
            "username": username,
            "name": name,
            "password": password,
            "confirm_password": confirm_password if confirm_password is not None else password,
        },
        follow_redirects=True,
    )


def _login_user(client, username, password):
    token = extract_csrf(client.get("/login").data)
    return client.post(
        "/login",
        data={"csrf_token": token, "username": username, "password": password},
        follow_redirects=True,
    )


def _login_admin(client, username, password):
    token = extract_csrf(client.get("/admin/login").data)
    return client.post(
        "/admin/login",
        data={"csrf_token": token, "username": username, "password": password},
        follow_redirects=True,
    )


def test_user_registration_and_duplicate_check(app, client):
    resp = _register_user(client, "priya01", "Priya Nair", "secret123")
    assert resp.status_code == 200
    assert b"Registration successful!" in resp.data

    with app.app_context():
        user = db.session.execute(db.select(User).where(User.username == "priya01")).scalar_one()
        assert user.name == "Priya Nair"
        assert user.password_hash != "secret123"
        assert user.check_password("secret123")

    dup_resp = _register_user(client, "priya01", "Priya Two", "secret123")
    assert dup_resp.status_code == 409
    assert b"Username already exists!" in dup_resp.data

    mismatch_resp = _register_user(client, "newuser", "New User", "secret123", "different")
    assert mismatch_resp.status_code == 400
    assert b"Passwords do not match" in mismatch_resp.data


def test_user_login_and_logout(client, create_user):
    create_user(username="meera", name="Meera Kapoor", password="mypassword")

    bad_resp = _login_user(client, "meera", "wrongpass")
    assert bad_resp.status_code == 401
    assert b"Invalid username or password!" in bad_resp.data

    ok_resp = _login_user(client, "meera", "mypassword")
    assert ok_resp.status_code == 200
    assert b"Welcome, Meera Kapoor" in ok_resp.data

    logout_token = extract_csrf(ok_resp.data)
    out_resp = client.post("/logout", data={"csrf_token": logout_token}, follow_redirects=True)
    assert out_resp.status_code == 200
    assert b"You have been logged out safely." in out_resp.data

    portal_after_logout = client.get("/portal", follow_redirects=True)
    assert b"User Login" in portal_after_logout.data


def test_unique_eight_digit_report_id_generation(app, monkeypatch):
    with app.app_context():
        existing = Complaint(
            report_id=12345678,
            reporter="Anonymous",
            category="Other",
            incident_date=datetime.date.today(),
            location="Campus",
            description="Existing record for collision test",
        )
        db.session.add(existing)
        db.session.commit()

        candidates = iter([12345678, 87654321])
        monkeypatch.setattr("models.random.randint", lambda _a, _b: next(candidates))
        generated = generate_unique_report_id()
        assert generated == 87654321
        assert 10000000 <= generated <= 99999999


def test_complaint_submission_anonymity_modes_and_validation(app, client, create_user):
    today = datetime.date.today()
    past_date = (today - datetime.timedelta(days=2)).isoformat()
    future_date = (today + datetime.timedelta(days=2)).isoformat()

    # 1. Guest + Anonymous = Yes
    token = extract_csrf(client.get("/submit").data)
    resp = client.post(
        "/submit",
        data={
            "csrf_token": token,
            "anonymous": "yes",
            "category": "Cyber Harassment",
            "incident_date": past_date,
            "location": "Social Media",
            "description": "Received threatening messages online.",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"IMPORTANT: Save your Report ID! You will need it to track or escalate your complaint." in resp.data
    assert b"Anonymous" in resp.data
    assert b"Pending" in resp.data

    # 2. Guest + Anonymous = No (with name)
    token = extract_csrf(client.get("/submit").data)
    resp = client.post(
        "/submit",
        data={
            "csrf_token": token,
            "anonymous": "no",
            "reporter_name": "Guest Reporter",
            "category": "Verbal Harassment",
            "incident_date": past_date,
            "location": "Bus Stop",
            "description": "Verbal intimidation near transit stop.",
            "evidence_text": "Witness contact available",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Guest Reporter" in resp.data

    # 3. Guest + Anonymous = No (missing name -> rejected)
    token = extract_csrf(client.get("/submit").data)
    bad_guest = client.post(
        "/submit",
        data={
            "csrf_token": token,
            "anonymous": "no",
            "reporter_name": "",
            "category": "Verbal Harassment",
            "incident_date": past_date,
            "location": "Bus Stop",
            "description": "Missing reporter name.",
        },
    )
    assert bad_guest.status_code == 400

    # 4. Future date rejected
    token = extract_csrf(client.get("/submit").data)
    bad_date = client.post(
        "/submit",
        data={
            "csrf_token": token,
            "anonymous": "yes",
            "category": "Other",
            "incident_date": future_date,
            "location": "Office",
            "description": "Future date should fail.",
        },
    )
    assert bad_date.status_code == 400
    assert b"Incident date cannot be in the future." in bad_date.data

    # 5. Logged-in + Anonymous = Yes (identity must NOT be stored)
    uid = create_user(username="rhea", name="Rhea Sen", password="password123")
    _login_user(client, "rhea", "password123")

    token = extract_csrf(client.get("/submit").data)
    anon_logged_in = client.post(
        "/submit",
        data={
            "csrf_token": token,
            "anonymous": "yes",
            "category": "Workplace/College Harassment",
            "incident_date": past_date,
            "location": "Office Wing C",
            "description": "Anonymous report submitted while logged in.",
        },
        follow_redirects=True,
    )
    assert anon_logged_in.status_code == 200
    assert b"Anonymous" in anon_logged_in.data

    # 6. Logged-in + Anonymous = No (auto-populates user.name and links user_id)
    token = extract_csrf(client.get("/submit").data)
    named_logged_in = client.post(
        "/submit",
        data={
            "csrf_token": token,
            "anonymous": "no",
            "category": "Physical Harassment",
            "incident_date": past_date,
            "location": "Parking Lot",
            "description": "Named report submitted while logged in.",
        },
        follow_redirects=True,
    )
    assert named_logged_in.status_code == 200
    assert b"Rhea Sen" in named_logged_in.data

    with app.app_context():
        all_rows = db.session.execute(db.select(Complaint)).scalars().all()
        assert len(all_rows) == 4
        anon_row = next(r for r in all_rows if r.location == "Office Wing C")
        assert anon_row.reporter == "Anonymous"
        assert anon_row.user_id is None
        named_row = next(r for r in all_rows if r.location == "Parking Lot")
        assert named_row.reporter == "Rhea Sen"
        assert named_row.user_id == uid

    # Portal should display the named report and NOT the anonymous one
    portal_resp = client.get("/portal")
    assert b"Physical Harassment" in portal_resp.data
    assert b"Workplace/College Harassment" not in portal_resp.data


def test_evidence_upload_whitelist_and_admin_download(app, client, create_admin):
    create_admin(username="admin", password="admin123")
    today_str = datetime.date.today().isoformat()

    # Invalid extension rejected
    token = extract_csrf(client.get("/submit").data)
    bad_upload = client.post(
        "/submit",
        data={
            "csrf_token": token,
            "anonymous": "yes",
            "category": "Cyber Harassment",
            "incident_date": today_str,
            "location": "Email",
            "description": "Suspicious attachment attempt.",
            "evidence_file": (io.BytesIO(b"MZ..."), "payload.exe"),
        },
        content_type="multipart/form-data",
    )
    assert bad_upload.status_code == 400
    assert b"Unsupported file type" in bad_upload.data

    # Valid extension accepted
    token = extract_csrf(client.get("/submit").data)
    good_upload = client.post(
        "/submit",
        data={
            "csrf_token": token,
            "anonymous": "yes",
            "category": "Cyber Harassment",
            "incident_date": today_str,
            "location": "Email",
            "description": "Harassing email headers attached.",
            "evidence_file": (io.BytesIO(b"evidence text content"), "chat_log.txt"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert good_upload.status_code == 200
    assert b"chat_log.txt" in good_upload.data

    with app.app_context():
        comp = db.session.execute(db.select(Complaint)).scalar_one()
        rid = comp.report_id
        assert comp.evidence == "chat_log.txt"
        assert comp.evidence_filename is not None

    # Unauthenticated download blocked (redirects to admin login)
    anon_dl = client.get(f"/admin/evidence/{rid}")
    assert anon_dl.status_code == 302
    assert "/admin/login" in anon_dl.headers["Location"]

    # Authenticated admin can download
    _login_admin(client, "admin", "admin123")
    admin_dl = client.get(f"/admin/evidence/{rid}")
    assert admin_dl.status_code == 200
    assert admin_dl.data == b"evidence text content"


def test_tracking_and_all_four_escalation_branches(app, client):
    today = datetime.date.today()
    with app.app_context():
        c_recent = Complaint(
            report_id=11111111,
            reporter="Anonymous",
            category="Verbal Harassment",
            incident_date=today - datetime.timedelta(days=6),
            location="Library",
            description="Recent complaint under 30 days.",
            status="Pending",
            submitted_date=today - datetime.timedelta(days=5),
            escalated=False,
        )
        c_eligible = Complaint(
            report_id=22222222,
            reporter="Anonymous",
            category="Cyber Harassment",
            incident_date=today - datetime.timedelta(days=36),
            location="Forum",
            description="Complaint open for 35 days.",
            status="Pending",
            submitted_date=today - datetime.timedelta(days=35),
            escalated=False,
        )
        c_already_escalated = Complaint(
            report_id=33333333,
            reporter="Anonymous",
            category="Physical Harassment",
            incident_date=today - datetime.timedelta(days=45),
            location="Gate 2",
            description="Already escalated case.",
            status=ESCALATED_STATUS,
            submitted_date=today - datetime.timedelta(days=40),
            escalated=True,
        )
        c_closed = Complaint(
            report_id=44444444,
            reporter="Anonymous",
            category="Other",
            incident_date=today - datetime.timedelta(days=40),
            location="Cafeteria",
            description="Resolved complaint.",
            status="Resolved",
            submitted_date=today - datetime.timedelta(days=38),
            escalated=False,
        )
        db.session.add_all([c_recent, c_eligible, c_already_escalated, c_closed])
        db.session.commit()

    # Tracking found & not found
    track_ok = client.get("/track?report_id=33333333")
    assert track_ok.status_code == 200
    assert b"33333333" in track_ok.data
    assert b"Escalated: Yes" in track_ok.data

    track_missing = client.get("/track?report_id=99999999")
    assert b"Complaint not found!" in track_missing.data

    # Escalation branch: invalid ID
    token = extract_csrf(client.get("/escalate").data)
    esc_invalid = client.post("/escalate", data={"csrf_token": token, "report_id": "99999999"})
    assert b"Invalid Report ID!" in esc_invalid.data

    # Escalation branch 4: < 30 days (5 days elapsed -> 25 remaining)
    esc_wait = client.post("/escalate", data={"csrf_token": token, "report_id": "11111111"})
    assert b"Days Since Complaint" in esc_wait.data
    assert b"30 days have not been completed. Remaining days: 25." in esc_wait.data

    # Escalation branch 3: >= 30 days (35 days elapsed -> escalated)
    esc_go = client.post("/escalate", data={"csrf_token": token, "report_id": "22222222"})
    assert b"Complaint successfully escalated! Your complaint has been flagged for Investigation Team review." in esc_go.data
    with app.app_context():
        updated = db.session.execute(db.select(Complaint).where(Complaint.report_id == 22222222)).scalar_one()
        assert updated.escalated is True
        assert updated.status == ESCALATED_STATUS

    # Escalation branch 2: already escalated
    esc_dup = client.post("/escalate", data={"csrf_token": token, "report_id": "33333333"})
    assert b"Complaint is already escalated." in esc_dup.data

    # Escalation branch 1: closed (Resolved or Rejected)
    esc_closed = client.post("/escalate", data={"csrf_token": token, "report_id": "44444444"})
    assert b"Complaint is already closed." in esc_closed.data


def test_admin_auth_protection_status_updates_and_statistics(app, client, create_admin):
    create_admin(username="admin", password="admin123")

    # Protected route redirects when unauthenticated
    unauth = client.get("/admin/dashboard")
    assert unauth.status_code == 302
    assert "/admin/login" in unauth.headers["Location"]

    # Invalid admin login
    bad_admin = _login_admin(client, "admin", "wrong")
    assert bad_admin.status_code == 401
    assert b"Invalid admin credentials!" in bad_admin.data

    # Valid admin login on empty DB -> avg len 0, no escalated complaints message
    ok_admin = _login_admin(client, "admin", "admin123")
    assert ok_admin.status_code == 200
    assert b"No complaints available." in ok_admin.data
    assert b"No escalated complaints available." in ok_admin.data

    # Insert complaints with lengths 10 and 11 -> math.ceil(21/2) == 11
    today = datetime.date.today()
    with app.app_context():
        c1 = Complaint(
            report_id=55555555,
            reporter="Anonymous",
            category="Cyber Harassment",
            incident_date=today,
            location="Online",
            description="1234567890",  # 10 chars
            status="Pending",
            submitted_date=today,
            escalated=False,
        )
        c2 = Complaint(
            report_id=66666666,
            reporter="Test User",
            category="Other",
            incident_date=today,
            location="Hall",
            description="12345678901",  # 11 chars
            status="Under Review",
            submitted_date=today,
            escalated=False,
        )
        db.session.add_all([c1, c2])
        db.session.commit()

        stats = compute_complaint_statistics([c1, c2])
        assert stats["total"] == 2
        assert stats["pending"] == 1
        assert stats["avg_description_length"] == math.ceil((10 + 11) / 2)
        assert stats["avg_description_length"] == 11
        assert stats["escalated_count"] == 0

    dash = client.get("/admin/dashboard")
    assert b"11" in dash.data

    # Update status via row form & quick update form
    token = extract_csrf(dash.data)
    upd1 = client.post(
        "/admin/complaints/55555555/status",
        data={"csrf_token": token, "status": "Under Review"},
        follow_redirects=True,
    )
    assert b"status updated to Under Review" in upd1.data

    token = extract_csrf(upd1.data)
    upd2 = client.post(
        "/admin/update-status",
        data={"csrf_token": token, "report_id": "66666666", "status": "Resolved"},
        follow_redirects=True,
    )
    assert b"status updated to Resolved" in upd2.data

    with app.app_context():
        r1 = db.session.execute(db.select(Complaint).where(Complaint.report_id == 55555555)).scalar_one()
        r2 = db.session.execute(db.select(Complaint).where(Complaint.report_id == 66666666)).scalar_one()
        assert r1.status == "Under Review"
        assert r2.status == "Resolved"


def test_csrf_rejection_and_quick_exit_present(client):
    home = client.get("/")
    assert home.status_code == 200
    assert b'id="quick-exit-btn"' in home.data
    assert b"Quick Exit" in home.data

    no_csrf = client.post("/track", data={"report_id": "12345678"})
    assert no_csrf.status_code == 400


def test_seed_database_idempotent_and_escalation_ready(app):
    with app.app_context():
        seed_database()
        seed_database()  # Second call should not duplicate rows

        admins = db.session.execute(db.select(Admin)).scalars().all()
        users = db.session.execute(db.select(User)).scalars().all()
        complaints = db.session.execute(db.select(Complaint)).scalars().all()

        assert len(admins) == 1
        assert admins[0].username == "admin"
        assert admins[0].check_password("admin123")

        assert len(users) == 1
        assert users[0].username == "demo_user"
        assert users[0].check_password("demo123")

        assert len(complaints) >= 4
        pending_35 = [
            c for c in complaints
            if c.status == "Pending" and c.days_since_submitted() >= 30
        ]
        pending_recent = [
            c for c in complaints
            if c.status == "Pending" and c.days_since_submitted() < 30
        ]
        assert len(pending_35) >= 1
        assert len(pending_recent) >= 1


def test_vercel_entrypoint_and_database_url_normalization():
    assert vercel_app is not None
    assert _normalize_database_url("postgres://user:pass@host/db") == "postgresql://user:pass@host/db"
    assert _normalize_database_url("sqlite:///local.db") == "sqlite:///local.db"
