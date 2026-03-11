# Placement Portal Application V2

This project is an API-first placement portal built for the IITM App Dev II workflow. It replaces spreadsheet, email, and manual follow-up based coordination with a single system for admins, companies, and students.

The app is intentionally kept simple to run and simple to explain. The backend is a Flask API, the frontend is a lightweight Vue dashboard shell served by Flask, data is stored in SQLite, caching is handled through Redis, and asynchronous work is handled through Celery.

## What The App Covers

- admin approval of company registrations
- admin approval and management of placement drives
- company profile management, drive management, and applicant review
- student registration, profile updates, and application tracking
- interview scheduling and placement history
- Redis-backed caching for dashboard reads
- Celery jobs for reminders, reports, and export flows

## Roles

### Admin

- logs in using a pre-seeded account
- approves or rejects company registrations
- approves, rejects, or closes placement drives
- searches and manages students and companies
- can activate, deactivate, blacklist, or remove accounts where allowed
- can review applications, placements, notifications, and generated reports

### Company

- registers and waits for admin approval
- updates company profile details
- creates, edits, closes, and reopens placement drives
- reviews applicants and moves them through shortlist, interview, reject, offer, and place states
- schedules interviews and triggers export jobs

### Student

- self-registers and logs in
- updates academic and profile details
- views approved drives only
- applies to drives
- tracks application updates, interview schedules, notifications, and placement history

## Stack

- Flask
- Flask-SQLAlchemy
- Vue 3 (CDN mode)
- Bootstrap 5
- SQLite
- Redis
- Celery
- Playwright

## Run Locally

1. Install dependencies:

```bash
uv sync
```

2. Start the API + frontend shell:

```bash
uv run python app.py
```

3. Open the app in a browser:

```text
http://127.0.0.1:8001
```

4. Start the Celery worker when you want background jobs active:

```bash
uv run celery -A backend.celery_worker.celery_app worker --loglevel=info
```

Redis-backed caching and Celery jobs work best when a local Redis instance is available. The rest of the application still remains easy to run for normal API and dashboard checks.

## Project Settings

Project-level runtime values, report metadata, artifact paths, and service configuration are centralized in `backend/project_settings.py`. That file is the single settings surface for the application and the submission scripts.

## Default Admin Login

- Email: `admin@placement-v2.local`
- Password: `admin123`

These values are defined in `backend/project_settings.py`.

## Run Tests

```bash
uv run pytest
```

For browser-visible UI runs:

```bash
uv run pytest tests/test_ui_browser.py --headed
```

The automated test suite covers the main workflow across auth, admin dashboard, company dashboard, student dashboard, placement tracking, Celery jobs, Redis caching, and browser-level UI workflows using isolated SQLite databases, live test servers, Flask test clients, and Playwright.

## Report And Submission Artifacts

The report source lives in `report/placement_portal_report.template.html`. It is generated into `report/placement_portal_report.html`, and the final PDF is rendered from that HTML into `report/placement_portal_report.pdf`. The ER diagram is generated as `report/placement_portal_er_diagram.svg`.

Generate the report source:

```bash
python3 scripts/generate_report.py
```

Render the PDF:

```bash
python3 scripts/render_report_pdf.py
```

Build and validate the submission zip:

```bash
python3 scripts/build_submission_zip.py
```

The zip is written to the project root as `placement-portal-application-v2.zip`.

## Project Layout

```text
placement-portal-application-v2/
├── app.py
├── celery_worker.py
├── backend/
│   ├── app.py
│   ├── app_factory.py
│   ├── cache_store.py
│   ├── celery_app.py
│   ├── celery_worker.py
│   ├── jobs/
│   ├── models/
│   ├── project_settings.py
│   ├── routes/
│   └── services/
├── frontend/
│   ├── src/
│   └── templates/
├── report/
├── scripts/
└── tests/
```

## Why It Was Built This Way

The goal was not to build a flashy product. The goal was to build something reliable for viva, easy to run locally, and easy to explain:

- one Flask application serving both the API and the frontend shell
- predictable startup with a local SQLite database
- clear split between backend and frontend folders
- explicit approval, status, and placement rules
- background jobs and caching added without overcomplicating the core flow
