# SHAKTIKAVACH — Implementation Plan

## 1. Overview & Architecture
**SHAKTIKAVACH — Online Harassment Reporting System** upgrades the existing Python CLI prototype (`shaktikavach.py`) into a production-ready, trauma-informed, responsive Flask web application with persistent SQLite storage, secure authentication, privacy-preserving anonymous reporting, 30-day escalation tracking, and an analytics-enabled Admin Portal.

### Directory & Module Structure
```
shaktikavach/
├── shaktikavach.py          # Original CLI prototype (preserved for reference)
├── implementation_plan.md   # Architecture, schema, routes, and UI specification
├── requirements.txt         # Pinned Python dependencies
├── config.py                # Environment-aware configuration (Dev, Testing, Production)
├── extensions.py            # Shared Flask extensions (SQLAlchemy db instance)
├── models.py                # ORM models: User, Admin, Complaint + domain constants
├── security.py              # CSRF protection, session guards, secure uploads, HTTP headers
├── seed.py                  # Idempotent demo/seed data initializer
├── app.py                   # Flask application factory (`create_app`) & server entrypoint
├── routes/
│   ├── __init__.py          # Blueprint registration
│   ├── main.py              # Public pages: Home (/), error handlers
│   ├── auth.py              # User auth: /register, /login, /logout, /portal
│   ├── complaints.py        # Reporting & lookup: /submit, /receipt/<id>, /track, /escalate
│   └── admin.py             # Protected admin routes: /admin/login, /admin/dashboard, etc.
├── templates/
│   ├── base.html            # Shared layout, trauma-informed theme, Quick Exit & Esc×2 safety
│   ├── index.html           # Calming hero & 4 primary action cards + discreet admin link
│   ├── register.html        # User registration with password confirmation
│   ├── login.html           # User login
│   ├── portal.html          # Logged-in user greeting & non-anonymous complaint history
│   ├── submit.html          # Guided trauma-informed complaint submission form
│   ├── receipt.html         # Post-submission Report ID confirmation & print/copy card
│   ├── track.html           # Public 8-digit Report ID tracker & progress indicator
│   ├── escalate.html        # 30-day escalation check, progress bar & confirmation
│   ├── admin_login.html     # Separate administrator sign-in screen
│   ├── admin_dashboard.html # KPIs, Chart.js analytics, searchable table, status update, escalated tab
│   └── errors/
│       ├── 404.html         # Friendly page-not-found screen
│       └── 500.html         # Friendly server-error screen
├── static/
│   ├── css/
│   │   └── styles.css       # Custom trauma-informed design system & responsive styles
│   └── js/
│       ├── app.js           # Quick Exit (button + double-Esc), form UX, char counter, copy ID
│       └── admin.js         # Chart.js rendering, table search/filters, modal drawer, tabs
├── uploads/                 # Sandboxed storage for uploaded evidence files (.gitkeep)
├── instance/                # Local SQLite database storage (auto-created)
├── tests/
│   ├── conftest.py          # Pytest fixtures, isolated temp DB & upload directory
│   └── test_shaktikavach.py # Comprehensive unit & integration test suite
└── README.md                # Setup, credentials, testing, and system requirements
```

### Architectural Principles
- **Application Factory Pattern (`create_app`)**: Clean separation of configuration, extensions, blueprints, and test isolation.
- **Database Portability**: SQLAlchemy ORM configured with SQLite (`instance/shaktikavach.db`) by default and easily switchable via `DATABASE_URL` to PostgreSQL.
- **1:1 Logic Continuity**: Every prompt workflow, validation rule, status string, escalation threshold (`>= 30` days), and `math.ceil` average description length calculation mirrors `shaktikavach.py`.

---

## 2. Database Schema

### `users` Table
| Column          | Type         | Constraints                        | Notes                                      |
|-----------------|--------------|------------------------------------|--------------------------------------------|
| `id`            | INTEGER      | PRIMARY KEY, AUTOINCREMENT         | Internal user identifier                   |
| `username`      | VARCHAR(80)  | UNIQUE, NOT NULL, INDEX            | Case-sensitive/trimmed unique login ID     |
| `name`          | VARCHAR(120) | NOT NULL                           | Display name (`Welcome, [Name]`)           |
| `password_hash` | VARCHAR(255) | NOT NULL                           | Werkzeug PBKDF2/scrypt salted password hash|
| `created_at`    | DATETIME     | NOT NULL, DEFAULT UTC NOW          | Registration timestamp                     |

### `admins` Table
| Column          | Type         | Constraints                        | Notes                                      |
|-----------------|--------------|------------------------------------|--------------------------------------------|
| `id`            | INTEGER      | PRIMARY KEY, AUTOINCREMENT         | Internal admin identifier                  |
| `username`      | VARCHAR(80)  | UNIQUE, NOT NULL                   | Seeded default: `admin`                    |
| `password_hash` | VARCHAR(255) | NOT NULL                           | Seeded default `admin123` stored hashed    |

### `complaints` Table
| Column              | Type         | Constraints                        | Notes                                              |
|---------------------|--------------|------------------------------------|----------------------------------------------------|
| `id`                | INTEGER      | PRIMARY KEY, AUTOINCREMENT         | Internal surrogate key                             |
| `report_id`         | INTEGER      | UNIQUE, NOT NULL, INDEX            | Guaranteed-unique 8-digit integer (`10000000`–`99999999`) |
| `user_id`           | INTEGER      | FOREIGN KEY (`users.id`), NULLABLE | **Always `NULL` when submitted anonymously**       |
| `reporter`          | VARCHAR(120) | NOT NULL                           | `"Anonymous"`, typed guest name, or `user.name`    |
| `category`          | VARCHAR(80)  | NOT NULL                           | One of the 5 exact categories                      |
| `incident_date`     | DATE         | NOT NULL                           | Validated `<= today`                               |
| `location`          | VARCHAR(200) | NOT NULL                           | Physical or online location                        |
| `description`       | TEXT         | NOT NULL                           | Detailed narrative                                 |
| `evidence`          | TEXT         | NOT NULL, DEFAULT `'None'`         | Original filename, text reference, or `'None'`     |
| `evidence_filename` | VARCHAR(255) | NULLABLE                           | Sanitized disk filename inside `uploads/`          |
| `status`            | VARCHAR(60)  | NOT NULL, DEFAULT `'Pending'`      | `Pending`, `Under Review`, `Resolved`, `Rejected`, `Escalated to Investigation Team` |
| `submitted_date`    | DATE         | NOT NULL                           | Auto-assigned submission date (`YYYY-MM-DD`)       |
| `escalated`         | BOOLEAN      | NOT NULL, DEFAULT `False`          | Escalation flag                                    |

### Exact Domain Constants
- **Categories (5):**
  1. `Verbal Harassment`
  2. `Cyber Harassment`
  3. `Physical Harassment`
  4. `Workplace/College Harassment`
  5. `Other`
- **Admin Status Transitions (4):**
  1. `Pending`
  2. `Under Review`
  3. `Resolved`
  4. `Rejected`
- **Escalation Status:** `Escalated to Investigation Team`

---

## 3. Routes & Workflow Specification

### Public & User Routes
| Route                       | Methods    | Auth     | Purpose & Exact Behavior |
|-----------------------------|------------|----------|--------------------------|
| `/`                         | `GET`      | Public   | Trauma-informed landing page with hero, 4 primary action cards, and discreet Admin Portal links. |
| `/register`                 | `GET, POST`| Public   | Registers user (`username`, `name`, `password`, `confirm_password`). Rejects duplicates with `"Username already exists!"`. Hashes password. |
| `/login`                    | `GET, POST`| Public   | Verifies credentials. On failure: `"Invalid username or password!"`. On success: greets `"Welcome, [Name]"` and directs to `/portal` or `/submit`. |
| `/logout`                   | `POST, GET`| User     | Clears user session keys securely and redirects home with confirmation. |
| `/portal`                   | `GET`      | User     | Displays `"Welcome, [Name]"`, quick link to `/submit`, and list of the user's non-anonymous reports (never anonymous reports). |
| `/submit`                   | `GET, POST`| Public / User | Supports Guest or Logged-in mode with Anonymity Toggle (`Yes`/`No`):<br>• Guest + Anonymous = Yes → `"Anonymous"`<br>• Guest + Anonymous = No → required `Your Name` input<br>• Logged-in + Anonymous = Yes → `"Anonymous"` (`user_id=None`)<br>• Logged-in + Anonymous = No → auto-populates `user.name` (`user_id=user.id`)<br>Validates category, non-future `incident_date`, location, description, and optional evidence file (`.png`, `.jpg`, `.jpeg`, `.pdf`, `.doc`, `.docx`, `.txt`, max 10 MB) or text reference (default `"None"`). Generates unique 8-digit `report_id`, sets `submitted_date=today`, `status="Pending"`, `escalated=False`. |
| `/receipt/<int:report_id>`  | `GET`      | Session-scoped | Displays generated 8-digit Report ID, one-click Copy button, print/download confirmation card, Reporter, Category, Status (`Pending`), and banner: `"IMPORTANT: Save your Report ID! You will need it to track or escalate your complaint."` Authorized via session `recent_receipts` (falls back to `/track`). |
| `/track`                    | `GET, POST`| Public   | Looks up complaint by 8-digit `report_id` (supports form `POST` and `?report_id=` query param). Displays Report ID, Category, Incident Date, Submitted On date, visual Status badge + step tracker, `Escalated: Yes` badge if escalated, and shortcut button to `/escalate?report_id=<id>`. Shows `"Complaint not found!"` if missing. |
| `/escalate`                 | `GET, POST`| Public   | Looks up complaint by `report_id`, computes `days = (today - submitted_date).days`, displays `"Days since complaint"`, and enforces:<br>1. Status in `["Resolved", "Rejected"]` → `"Complaint is already closed."`<br>2. `escalated` is `True` → `"Complaint is already escalated."`<br>3. `days >= 30` (on `POST`) → sets `escalated = True`, `status = "Escalated to Investigation Team"`, displays `"Complaint successfully escalated! Your complaint has been flagged for Investigation Team review."`<br>4. `days < 30` → computes `remaining = 30 - days`, displays `"30 days have not been completed. Remaining days: [remaining]."` with a 30-day progress bar.<br>Unknown ID → `"Invalid Report ID!"`. |

### Admin Routes
| Route                                     | Methods     | Auth  | Purpose & Behavior |
|-------------------------------------------|-------------|-------|--------------------|
| `/admin/login`                            | `GET, POST` | Public| Separate admin authentication form verifying against hashed `admins` table. |
| `/admin/logout`                           | `POST, GET` | Admin | Clears admin session keys and redirects to `/admin/login` or `/`. |
| `/admin/dashboard`                        | `GET`       | Admin | Protected dashboard with:<br>• **View All Complaints** (search, category/status/escalation filters, expandable description modal/drawer, evidence download link or `"None"`).<br>• **Update Complaint Status** (inline row selector + quick Report ID lookup form).<br>• **Statistics & Analytics** (Total Complaints, Pending Complaints, Average Description Length via `math.ceil(total_length / total)` or `0`, Escalated Complaints Count; Chart.js bar/doughnut charts by Category and Status).<br>• **View Escalated Complaints** tab (`escalated == True` with Report ID, Reporter, Category, Status, Days Elapsed; empty state `"No escalated complaints available."`). |
| `/admin/complaints/<int:report_id>/status`| `POST`      | Admin | Updates a complaint's status (`Pending`, `Under Review`, `Resolved`, `Rejected`) and flashes/returns confirmation toast. |
| `/admin/update-status`                    | `POST`      | Admin | Alternative Report ID + Status form handler for quick lookup updates on the dashboard. |
| `/admin/evidence/<int:report_id>`         | `GET`       | Admin | Admin-only authenticated download/view endpoint for uploaded evidence files with `X-Content-Type-Options: nosniff`. |

---

## 4. UI Pages & Trauma-Informed Design System

### Visual & Accessibility Palette
- **Primary Brand:** Deep Slate Indigo (`#1E293B` / `#312E81`) — conveys calm institutional trust.
- **Calm Accent:** Soft Teal (`#0D9488` / `#CCFBF1`) — reassuring interactive cues and positive confirmations.
- **Background:** Warm Neutral Off-White (`#F8FAFC` / `#F5F5F4`) with crisp white elevated cards (`#FFFFFF`) and subtle slate borders (`#E2E8F0`).
- **Safety / Quick Exit:** High-visibility warm coral/rose pill (`#BE123C`) in the top navigation bar, clearly labeled **"Quick Exit"**.
- **Typography:** Clean sans-serif (`Inter`, `system-ui`, `-apple-system`, sans-serif) with comfortable line height (`1.6`), generous whitespace, and WCAG AA contrast (`>= 4.5:1`).

### Safety & Trauma-Informed Features
1. **Quick Exit Mechanism (`base.html` + `app.js`):**
   - Always visible sticky top-bar button (`Quick Exit`) + keyboard shortcut (`Esc` pressed twice within 1 second).
   - Immediately calls `window.history.replaceState(null, "", "https://www.google.com")` (where permitted) and `window.location.replace("https://www.google.com")` to wipe the current page from browser Back history.
2. **Low-Friction Reporting (`submit.html`):**
   - Clear reassuring banner explaining anonymity guarantees.
   - Radio/segmented toggle for **"Submit Anonymously? Yes / No"** dynamically reveals or hides the optional name field (for guests) or displays the logged-in user's name preview (when non-anonymous).
   - Live character counter on the incident description textarea.
   - Drag-and-drop / click file input showing accepted formats & 10 MB limit, plus optional text reference fallback.
3. **Printable & Copyable Receipt (`receipt.html`):**
   - Large monospace 8-digit Report ID box with one-click **Copy Report ID** button + visual toast feedback.
   - Print button (`@media print` styling) and Download `.txt` summary button for safekeeping offline.
4. **Clear Tracking & Escalation (`track.html`, `escalate.html`):**
   - Visual 4-step status progress bar (`Pending` → `Under Review` → `Escalated / Investigation` → `Resolved / Closed`) with distinct accessible badges.
   - Visual 30-day progress meter (`days / 30`) on the escalation screen.
5. **Responsive Mobile-First Layout:**
   - Collapsible mobile navigation drawer while keeping **Quick Exit** permanently accessible outside the collapsed menu on all viewports (`375px` mobile through `1440px+` desktop).

---

## 5. Security, Privacy & Verification Plan
- **CSRF Protection:** Custom synchronizer-token CSRF validation (`csrf_token` hidden input in every `POST` form, validated via `before_request` hook on all state-changing `POST` requests).
- **Password Hashing:** `werkzeug.security.generate_password_hash` and `check_password_hash` for both users and admins.
- **Upload Safety:** Extension whitelist (`.png`, `.jpg`, `.jpeg`, `.pdf`, `.doc`, `.docx`, `.txt`), `MAX_CONTENT_LENGTH = 10 MB`, `werkzeug.utils.secure_filename`, randomized/Report-ID-prefixed filenames, and admin-authenticated download endpoint.
- **Privacy Guarantee:** Anonymous complaints never persist `user_id` or user identity even when submitted during an active user session.
- **Automated Tests (`pytest`):** Cover registration, duplicate username rejection, login success/failure, unique 8-digit ID generation, all 4 anonymity combinations, future date rejection, evidence upload & validation, tracking, all 4 escalation branches + invalid ID, admin auth redirect, status updates, `math.ceil` average description length, and Quick Exit / CSRF protections.
- **Browser E2E Verification:** Verify all user, guest, escalation, and admin workflows visually across desktop and mobile viewports.
