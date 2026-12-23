# SHAKTIKAVACH — Online Harassment Reporting System

**SHAKTIKAVACH** is a responsive, trauma-informed web application built with **Flask** and **SQLite** for reporting, tracking, and escalating harassment complaints safely and confidentially. It upgrades the original Python CLI prototype ([`shaktikavach.py`](shaktikavach.py)) into an accessible web platform for individual reporters and administrators.

---

## Key Features

### Trauma-Informed User Experience & Safety
- **Quick Exit Safety Control:** A high-visibility **Quick Exit** button in the top navigation bar—plus the **`Esc` twice** keyboard shortcut—immediately redirects the tab to `https://www.google.com` and replaces browser history state.
- **Zero-Friction Anonymous Reporting:** Submit complaints without creating an account. Even logged-in users can toggle **Submit Anonymously? Yes**, ensuring zero database linkage (`user_id = NULL`, `reporter = "Anonymous"`).
- **8-Digit Report ID & Receipt:** Every report receives a unique 8-digit numeric ID (`10000000`–`99999999`) with a one-click Copy button, printable confirmation view, and `.txt` receipt download.
- **Public Complaint Tracking (`/track`):** Look up status, incident/submission dates, progress stages, and escalation flags using only the 8-digit Report ID.
- **30-Day Escalation Workflow (`/escalate`):** Automatically checks days elapsed since submission and enforces:
  - Closed reports (`Resolved` / `Rejected`) cannot be escalated.
  - Already escalated reports are flagged clearly.
  - Open reports at **30+ days** escalate to `Escalated to Investigation Team`.
  - Reports under **30 days** display a progress meter and exact remaining days (`30 - days`).

### Administrator Portal (`/admin/login`, `/admin/dashboard`)
- **Protected Admin Session:** All dashboard, status update, and evidence download endpoints enforce authenticated admin access.
- **KPI Summary & Visual Analytics:** Displays Total Complaints, Pending Complaints, Average Description Length (`math.ceil(total_length / total)`), Escalated Complaints Count, and interactive **Chart.js** breakdowns by category and status.
- **Search, Filter & Case Inspection:** Search across Report ID, reporter, location, or description; filter by category, status, or escalation; inspect full incident narratives in a detail modal; and securely download uploaded evidence files.
- **Status Management & Escalated Queue:** Update complaint status (`Pending`, `Under Review`, `Resolved`, `Rejected`) inline or by Report ID, and review escalated complaints in a dedicated tab.

---

## System Requirements
- **Python:** 3.10 or higher (verified on Python 3.14.10)
- **Package Manager:** `pip`
- **Browser:** Any modern browser (Google Chrome, Microsoft Edge, Mozilla Firefox, Apple Safari)
- **Hardware:** Minimum 2 GB RAM, ~100 MB free disk space
- **Operating System:** Cross-platform (Windows, macOS, Linux)

---

## Installation & Running Locally

1. **Navigate to the project directory:**
   ```bash
   cd shaktikavach
   ```

2. **(Optional) Create and activate a virtual environment:**
   ```bash
   # Windows (PowerShell)
   python -m venv .venv
   .venv\Scripts\Activate.ps1

   # macOS / Linux
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the web application:**
   ```bash
   python app.py
   ```
   Open **http://127.0.0.1:5000/** in your browser.
   On first startup, the SQLite database (`instance/shaktikavach.db`) is automatically initialized and seeded with demo accounts and sample complaints.

### Optional Environment Variables
| Variable        | Default                                         | Description |
|-----------------|-------------------------------------------------|-------------|
| `SECRET_KEY`    | Built-in development fallback                   | Set a strong random string in production. |
| `DATABASE_URL`  | `sqlite:///.../instance/shaktikavach.db`        | Override to connect PostgreSQL or another SQLAlchemy DB. |
| `UPLOAD_FOLDER` | `./uploads`                                     | Directory where sanitized evidence uploads are saved. |
| `PORT`          | `5000`                                          | Port for the local Flask server. |
| `FLASK_DEBUG`   | `false`                                         | Set `true` only during local development. |

---

## Deploying to Vercel

This repository includes [`vercel.json`](vercel.json) and [`api/index.py`](api/index.py) configured for Vercel's `@vercel/python` runtime, plus automatic `/tmp` fallback when running on Vercel.

> **Important Serverless Note:** Vercel serverless functions use an ephemeral `/tmp` filesystem that resets across cold starts and separate function instances. Using SQLite on `/tmp` works for quick previews/demos, while production persistence requires setting `DATABASE_URL` to a managed PostgreSQL database (such as Vercel Postgres, Neon, or Supabase) and using cloud object storage (e.g., Vercel Blob / S3) for evidence uploads.

### Step-by-Step Vercel Deployment
1. Push your repository to GitHub.
2. Go to [vercel.com/new](https://vercel.com/new) and sign in with your GitHub account.
3. Click **Import** next to your `shaktikavach` repository.
4. Keep **Framework Preset** as **Other** (Vercel automatically reads `vercel.json`).
5. Under **Environment Variables**, add:
   - `SECRET_KEY` — a strong random string (e.g., output of `python -c "import secrets; print(secrets.token_hex(32))"`).
   - *(Recommended for persistent storage)* `DATABASE_URL` — your PostgreSQL connection string (and add `psycopg2-binary` to `requirements.txt`).
6. Click **Deploy** and wait for the build to complete.
7. Open the generated `https://<your-project>.vercel.app` URL and test `/`, `/submit`, `/track`, `/escalate`, and `/admin/login`.

---

## Demo Credentials & Sample Report IDs

### Accounts
| Role  | Login URL       | Username    | Password   |
|-------|-----------------|-------------|------------|
| Admin | `/admin/login`  | `admin`     | `admin123` |
| User  | `/login`        | `demo_user` | `demo123`  |

### Pre-Seeded Sample Report IDs (for Testing)
| Report ID  | Category                     | Status                          | Submitted | Ideal Workflow to Test |
|------------|------------------------------|---------------------------------|-----------|------------------------|
| `48291034` | Workplace/College Harassment | `Pending`                       | 35 days ago | **30-Day Escalation (Eligible immediately)** |
| `73920415` | Cyber Harassment             | `Pending`                       | 5 days ago  | Remaining-days countdown (`25` days left) & `demo_user` Portal |
| `61508293` | Verbal Harassment            | `Under Review`                  | 14 days ago | Complaint tracking progress stages |
| `29471850` | Physical Harassment          | `Escalated to Investigation Team` | 42 days ago | Already escalated check & Admin Escalated tab |
| `85039127` | Other                        | `Resolved`                      | 22 days ago | Closed complaint escalation block |

---

## Running Automated Tests

Run the full `pytest` unit and integration suite:
```bash
python -m pytest -v
```

Test coverage includes:
- User registration, duplicate username rejection, password hashing, login/logout
- Unique 8-digit Report ID generation & collision retry
- Guest and logged-in anonymity modes (verifying `user_id` is never linked on anonymous submissions)
- Future date validation, file upload extension whitelist, and admin-only evidence download
- Public tracking and all 4 escalation branches (`<30` days, `>=30` days, already escalated, closed, invalid ID)
- Admin route protection, status updates, `math.ceil` average description length calculation, and CSRF rejection

---

## Project Structure

```text
shaktikavach/
├── app.py                   # Flask app factory & server entrypoint
├── config.py                # Dev & Testing configurations
├── extensions.py            # SQLAlchemy instance
├── models.py                # User, Admin, Complaint models & domain constants
├── security.py              # CSRF protection, auth guards, secure uploads, headers
├── seed.py                  # Idempotent demo data seeder
├── shaktikavach.py          # Original Python CLI prototype
├── implementation_plan.md   # Architecture, schema, route, and UI plan
├── requirements.txt         # Pinned dependencies
├── routes/
│   ├── main.py              # Home route (/)
│   ├── auth.py              # /register, /login, /logout, /portal
│   ├── complaints.py        # /submit, /receipt/<id>, /track, /escalate
│   └── admin.py             # /admin/login, /admin/dashboard, status & evidence routes
├── templates/               # Trauma-informed Jinja2 HTML templates
├── static/                  # Modular CSS & vanilla JS (app.js, admin.js)
├── uploads/                 # Stored evidence attachments
└── tests/                   # Pytest fixtures and test suite
```
