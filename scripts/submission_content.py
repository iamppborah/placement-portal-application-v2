from __future__ import annotations

from html import escape
from pathlib import Path
from string import Template

from backend.project_settings import AppSettings


def build_technology_rows() -> list[tuple[str, str]]:
    return [
        ("Flask", "Main backend framework for routing, request handling, and JSON responses."),
        ("Flask-SQLAlchemy / SQLAlchemy", "Data models, relationships, enums, and programmatic database creation."),
        ("SQLite", "Required local relational database for the project."),
        ("Vue 3 (CDN mode)", "Frontend shell for role-based dashboards without adding a separate build system."),
        ("Bootstrap 5", "Lightweight responsive UI scaffolding for the single-page dashboard shell."),
        ("Redis", "Caching layer for search-heavy and listing-heavy dashboard reads."),
        ("Celery", "Background jobs for reminders, monthly reports, and CSV export workflows."),
        ("pytest", "Automated backend and integration testing across milestone flows."),
        ("uv", "Dependency and environment management for predictable local startup."),
    ]


def build_api_endpoint_rows() -> list[tuple[str, str]]:
    return [
        ("/api/auth/login", "Role-aware login for admin, company, and student sessions."),
        ("/api/admin/dashboard", "Admin search, approvals, account control, placements, and reports overview."),
        ("/api/company/drives", "Company drive creation and drive-management resource."),
        ("/api/company/applications/{application_id}/status", "Applicant progression across shortlist, interview, reject, and place decisions."),
        ("/api/student/dashboard", "Student dashboard with cached job listings, applications, placements, and notifications."),
        ("/api/admin/jobs/run-monthly-report", "Manual trigger endpoint for the monthly admin report job."),
    ]


def build_report_blocks() -> list[dict]:
    return [
        {"type": "title", "text": AppSettings.PROJECT_TITLE},
        {
            "type": "lead",
            "text": (
                "Project report for the IITM App Dev II Placement Portal Application. The system replaces "
                "spreadsheet and email based placement handling with role-based workflows for admin, "
                "company, and student users."
            ),
        },
        {"type": "heading", "text": "1. Student Details"},
        {
            "type": "key_value_list",
            "rows": [
                {"label": "Name", "value": AppSettings.STUDENT_NAME},
                {"label": "Roll Number", "value": AppSettings.STUDENT_ROLL_NUMBER},
                {"label": "Email", "value": AppSettings.STUDENT_EMAIL},
                {"label": "Project Title", "value": AppSettings.PROJECT_TITLE},
            ],
        },
        {"type": "heading", "text": "2. Problem Statement and Approach"},
        {
            "type": "paragraph",
            "text": (
                "The project objective is to build a Flask and Vue based placement portal that supports three "
                "roles: Admin, Company, and Student. The application manages company onboarding, drive "
                "approvals, student applications, interview scheduling, application status updates, placement "
                "history, asynchronous reporting jobs, and cached dashboard reads using SQLite, Redis, and Celery."
            ),
        },
        {
            "type": "paragraph",
            "text": (
                "The implementation was kept intentionally simple and explainable. The backend uses Flask "
                "blueprints, SQLAlchemy models, session-based authentication, Redis-backed caching, and Celery "
                "tasks; the frontend uses Vue in CDN mode with Bootstrap for a lightweight dashboard shell. "
                "The codebase is split cleanly into frontend and backend folders so the overall structure "
                "remains easy to justify during viva."
            ),
        },
        {"type": "heading", "text": "3. AI/LLM Declaration"},
        {
            "type": "paragraph",
            "text": (
                "AI/LLM assistance was used during development in the form of coding assistance, refactoring "
                f"help, test generation, and report/documentation drafting. The main tool used for this support "
                f"was {AppSettings.AI_TOOL_NAME}."
            ),
        },
        {
            "type": "paragraph",
            "text": (
                f"Approximate extent of use in the final submission is {AppSettings.AI_USAGE_PERCENTAGE}. "
                f"{AppSettings.AI_USAGE_SUMMARY}"
            ),
        },
        {"type": "heading", "text": "4. Technologies and Libraries Used"},
        {
            "type": "table",
            "headers": ["Technology", "Purpose"],
            "widths": [0.26, 0.74],
            "rows": [[name, purpose] for name, purpose in build_technology_rows()],
        },
        {"type": "heading", "text": "5. Database Schema and ER Diagram"},
        {
            "type": "paragraph",
            "text": (
                "The schema is centered on a shared User table with role-specific profile tables for students "
                "and companies. Placement drives are created by company users, students apply to drives, "
                "interview schedules are tracked separately, and final outcomes are preserved in a dedicated "
                "placement table so that history remains available even after later status changes."
            ),
        },
        {
            "type": "bullet_list",
            "items": [
                "User: authentication, role, approval status, and account lifecycle state.",
                "StudentProfile: academic information, skills, experience summary, and resume reference.",
                "CompanyProfile: company metadata, HR contact details, and recruiter-facing profile fields.",
                "PlacementDrive: job posting details, eligibility, deadline, package, location, and status.",
                "Application: student-drive mapping, application timeline, status, and review feedback.",
                "InterviewSchedule: scheduled interview metadata stored as a one-to-one extension of an application.",
                "Placement: durable final placement history linked back to the application record.",
                "GeneratedArtifact and NotificationLog: background-job outputs such as monthly reports, exports, and alerts.",
            ],
        },
        {
            "type": "image",
            "path": AppSettings.ER_DIAGRAM_PATH.name,
            "caption": "ER diagram for the placement portal schema.",
            "width": 980,
            "height": 675,
        },
        {
            "type": "small",
            "text": (
                "Key constraints: unique user emails, unique student identifiers, unique company names, and "
                "a unique (student_id, drive_id) application constraint to prevent duplicate applications."
            ),
        },
        {"type": "heading", "text": "6. API Resource Endpoints"},
        {
            "type": "paragraph",
            "text": (
                "The project follows an API-first design. The backend exposes JSON endpoints for authentication, "
                "admin actions, company workflows, student workflows, and background job triggers, while the "
                "frontend consumes these resources from a single Vue entry shell. The submission ZIP includes "
                "api.yaml as a concise OpenAPI-style reference for the main resources and request shapes."
            ),
        },
        {
            "type": "table",
            "headers": ["Endpoint", "Purpose"],
            "widths": [0.34, 0.66],
            "rows": [[endpoint, purpose] for endpoint, purpose in build_api_endpoint_rows()],
        },
        {"type": "heading", "text": "7. Architecture and Implemented Features"},
        {
            "type": "paragraph",
            "text": (
                "The application uses a small split structure. backend/app.py and backend/app_factory.py "
                "bootstrap the Flask API, backend/routes contains the route groups for auth, admin, company, "
                "student, and utility flows, backend/models defines the schema and enums, backend/services "
                "contains auth, serializer, cache, bootstrap, and job-support helpers, backend/jobs contains "
                "Celery tasks, and frontend/templates plus frontend/src contain the Vue entry shell served by Flask."
            ),
        },
        {
            "type": "bullet_list",
            "items": [
                "Pre-seeded admin account with a separate admin login flow.",
                "Company registration with pending / rejected approval handling before dashboard access.",
                "Admin dashboard for search, approvals, account-status control, placement visibility, and job triggers.",
                "Company dashboard for profile updates, drive management, applicant review, interview scheduling, placement decisions, and exports.",
                "Student dashboard for profile updates, cached job discovery, applications, notifications, and offer download flow.",
                "Placement tracking through statuses such as Applied, Shortlisted, Interview, Rejected, Offered, and Placed.",
                "Redis caching for high-read dashboard slices and Celery jobs for reminders, monthly reports, and CSV exports.",
                "Automated backend and integration tests covering the main milestone workflows.",
            ],
        },
        {"type": "heading", "text": "8. Video Link"},
        {
            "type": "paragraph",
            "text": f"Drive Link: {AppSettings.REPORT_VIDEO_LINK}",
        },
    ]


def render_video_link_markup() -> str:
    link = AppSettings.REPORT_VIDEO_LINK.strip()
    if not link:
        return "<p>Google Drive link will be added before submission.</p>"
    safe_link = escape(link, quote=True)
    return f'<p><a href="{safe_link}">{safe_link}</a></p>'


def render_html_list(items: list[str]) -> str:
    return "\n".join(f"          <li>{escape(item)}</li>" for item in items)


def render_html_table(headers: list[str], rows: list[list[str]]) -> str:
    header_markup = "\n".join(f"            <th>{escape(header)}</th>" for header in headers)
    body_rows = []
    for row in rows:
        cell_markup = "\n".join(f"              <td>{escape(str(cell))}</td>" for cell in row)
        body_rows.append(f"          <tr>\n{cell_markup}\n          </tr>")
    return (
        "      <table>\n"
        "        <thead>\n"
        "          <tr>\n"
        f"{header_markup}\n"
        "          </tr>\n"
        "        </thead>\n"
        "        <tbody>\n"
        f"{chr(10).join(body_rows)}\n"
        "        </tbody>\n"
        "      </table>"
    )


def build_report_html() -> str:
    template = Template(AppSettings.REPORT_TEMPLATE_PATH.read_text(encoding="utf-8"))
    context = {
        "project_title": escape(AppSettings.PROJECT_TITLE),
        "student_name": escape(AppSettings.STUDENT_NAME),
        "student_roll_number": escape(AppSettings.STUDENT_ROLL_NUMBER),
        "student_email": escape(AppSettings.STUDENT_EMAIL),
        "problem_statement_intro": escape(
            "The project objective is to build a Flask and Vue based placement portal that supports three "
            "roles: Admin, Company, and Student. The application manages company onboarding, drive approvals, "
            "student applications, interview scheduling, application status updates, placement history, "
            "asynchronous reporting jobs, and cached dashboard reads using SQLite, Redis, and Celery."
        ),
        "problem_statement_body": escape(
            "The implementation was kept intentionally simple and explainable. The backend uses Flask "
            "blueprints, SQLAlchemy models, session-based authentication, Redis-backed caching, and Celery "
            "tasks; the frontend uses Vue in CDN mode with Bootstrap for a lightweight dashboard shell. "
            "The codebase is split cleanly into frontend and backend folders so the overall structure remains "
            "easy to justify during viva."
        ),
        "ai_tool_name": escape(AppSettings.AI_TOOL_NAME),
        "ai_usage_percent": escape(AppSettings.AI_USAGE_PERCENTAGE),
        "ai_usage_summary": escape(AppSettings.AI_USAGE_SUMMARY),
        "technology_rows_markup": render_html_table(
            ["Technology", "Purpose"],
            [[name, purpose] for name, purpose in build_technology_rows()],
        ),
        "db_schema_intro": escape(
            "The schema is centered on a shared User table with role-specific profile tables for students "
            "and companies. Placement drives are created by company users, students apply to drives, "
            "interview schedules are tracked separately, and final outcomes are preserved in a dedicated "
            "placement table so that history remains available even after later status changes."
        ),
        "db_schema_items_markup": render_html_list(
            [
                "User: authentication, role, approval status, and account lifecycle state.",
                "StudentProfile: academic information, skills, experience summary, and resume reference.",
                "CompanyProfile: company metadata, HR contact details, and recruiter-facing profile fields.",
                "PlacementDrive: job posting details, eligibility, deadline, package, location, and status.",
                "Application: student-drive mapping, application timeline, status, and review feedback.",
                "InterviewSchedule: scheduled interview metadata stored as a one-to-one extension of an application.",
                "Placement: durable final placement history linked back to the application record.",
                "GeneratedArtifact and NotificationLog: background-job outputs such as monthly reports, exports, and alerts.",
            ]
        ),
        "db_schema_note": escape(
            "Key constraints: unique user emails, unique student identifiers, unique company names, and a "
            "unique (student_id, drive_id) application constraint to prevent duplicate applications."
        ),
        "api_endpoints_intro": escape(
            "The project follows an API-first design. The backend exposes JSON endpoints for authentication, "
            "admin actions, company workflows, student workflows, and background job triggers, while the "
            "frontend consumes these resources from a single Vue entry shell. The submission ZIP includes "
            "api.yaml as a concise OpenAPI-style reference for the main resources and request shapes."
        ),
        "api_rows_markup": render_html_table(
            ["Endpoint", "Purpose"],
            [[endpoint, purpose] for endpoint, purpose in build_api_endpoint_rows()],
        ),
        "architecture_intro": escape(
            "The application uses a small split structure. backend/app.py and backend/app_factory.py bootstrap "
            "the Flask API, backend/routes contains the route groups for auth, admin, company, student, and "
            "utility flows, backend/models defines the schema and enums, backend/services contains auth, "
            "serializer, cache, bootstrap, and job-support helpers, backend/jobs contains Celery tasks, and "
            "frontend/templates plus frontend/src contain the Vue entry shell served by Flask."
        ),
        "architecture_items_markup": render_html_list(
            [
                "Pre-seeded admin account with a separate admin login flow.",
                "Company registration with pending / rejected approval handling before dashboard access.",
                "Admin dashboard for search, approvals, account-status control, placement visibility, and job triggers.",
                "Company dashboard for profile updates, drive management, applicant review, interview scheduling, placement decisions, and exports.",
                "Student dashboard for profile updates, cached job discovery, applications, notifications, and offer download flow.",
                "Placement tracking through statuses such as Applied, Shortlisted, Interview, Rejected, Offered, and Placed.",
                "Redis caching for high-read dashboard slices and Celery jobs for reminders, monthly reports, and CSV exports.",
                "Automated backend and integration tests covering the main milestone workflows.",
            ]
        ),
        "video_link_markup": render_video_link_markup(),
    }
    return template.substitute(context)


def build_er_diagram_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="1480" height="1020" viewBox="0 0 1480 1020">
  <style>
    .bg { fill: #fbf6ea; }
    .box { fill: #f8f1df; stroke: #24313a; stroke-width: 3; rx: 18; ry: 18; }
    .band { fill: #e7dcc5; }
    .page-title { font: 700 30px 'Helvetica'; fill: #23313a; }
    .title { font: 700 24px 'Helvetica'; fill: #23313a; }
    .text { font: 18px 'Helvetica'; fill: #23313a; }
    .line { stroke: #874c28; stroke-width: 5; fill: none; }
    .label { font: 700 18px 'Helvetica'; fill: #874c28; }
  </style>
  <rect class="bg" x="0" y="0" width="1480" height="1020" />
  <text class="page-title" x="50" y="46">Placement Portal Application V2 - ER Diagram</text>

  <rect class="box" x="50" y="90" width="320" height="195" />
  <rect class="band" x="50" y="90" width="320" height="46" rx="18" ry="18" />
  <text class="title" x="68" y="121">users</text>
  <text class="text" x="68" y="158">id (PK)</text>
  <text class="text" x="68" y="188">full_name, email, phone</text>
  <text class="text" x="68" y="218">role, approval_status</text>
  <text class="text" x="68" y="248">account_status, created_at</text>

  <rect class="box" x="450" y="70" width="355" height="180" />
  <rect class="band" x="450" y="70" width="355" height="46" rx="18" ry="18" />
  <text class="title" x="468" y="101">company_profiles</text>
  <text class="text" x="468" y="140">id (PK), user_id (FK, unique)</text>
  <text class="text" x="468" y="170">company_name, industry</text>
  <text class="text" x="468" y="200">location, website</text>
  <text class="text" x="468" y="230">HR contact fields</text>

  <rect class="box" x="450" y="290" width="355" height="210" />
  <rect class="band" x="450" y="290" width="355" height="46" rx="18" ry="18" />
  <text class="title" x="468" y="321">student_profiles</text>
  <text class="text" x="468" y="360">id (PK), user_id (FK, unique)</text>
  <text class="text" x="468" y="390">student_identifier</text>
  <text class="text" x="468" y="420">department, program, graduation_year</text>
  <text class="text" x="468" y="450">cgpa, skills, resume_filename</text>

  <rect class="box" x="910" y="80" width="500" height="235" />
  <rect class="band" x="910" y="80" width="500" height="46" rx="18" ry="18" />
  <text class="title" x="928" y="111">placement_drives</text>
  <text class="text" x="928" y="150">id (PK), company_id (FK)</text>
  <text class="text" x="928" y="180">title, job_description</text>
  <text class="text" x="928" y="210">eligibility_criteria, skills_required</text>
  <text class="text" x="928" y="240">salary_package, location</text>
  <text class="text" x="928" y="270">application_deadline, status</text>

  <rect class="box" x="910" y="365" width="500" height="230" />
  <rect class="band" x="910" y="365" width="500" height="46" rx="18" ry="18" />
  <text class="title" x="928" y="396">applications</text>
  <text class="text" x="928" y="435">id (PK), student_id (FK), drive_id (FK)</text>
  <text class="text" x="928" y="465">status, feedback</text>
  <text class="text" x="928" y="495">applied_at, last_updated_at</text>
  <text class="text" x="928" y="525">unique(student_id, drive_id)</text>

  <rect class="box" x="910" y="685" width="500" height="210" />
  <rect class="band" x="910" y="685" width="500" height="46" rx="18" ry="18" />
  <text class="title" x="928" y="716">placements</text>
  <text class="text" x="928" y="755">id (PK), application_id (FK)</text>
  <text class="text" x="928" y="785">student_id, company_id, drive_id</text>
  <text class="text" x="928" y="815">position_title, salary_package</text>
  <text class="text" x="928" y="845">joining_date, status</text>

  <rect class="box" x="50" y="365" width="320" height="155" />
  <rect class="band" x="50" y="365" width="320" height="46" rx="18" ry="18" />
  <text class="title" x="68" y="396">interview_schedules</text>
  <text class="text" x="68" y="435">id (PK), application_id (FK, unique)</text>
  <text class="text" x="68" y="465">scheduled_for, mode</text>
  <text class="text" x="68" y="495">meeting_link, interviewer_name</text>

  <rect class="box" x="50" y="700" width="320" height="175" />
  <rect class="band" x="50" y="700" width="320" height="46" rx="18" ry="18" />
  <text class="title" x="68" y="731">generated_artifacts</text>
  <text class="text" x="68" y="770">id (PK), owner_user_id (FK)</text>
  <text class="text" x="68" y="800">artifact_type, status, title</text>
  <text class="text" x="68" y="830">file_name, mime_type</text>

  <rect class="box" x="450" y="715" width="355" height="170" />
  <rect class="band" x="450" y="715" width="355" height="46" rx="18" ry="18" />
  <text class="title" x="468" y="746">notification_logs</text>
  <text class="text" x="468" y="785">id (PK), recipient_user_id (FK)</text>
  <text class="text" x="468" y="815">channel, notification_type</text>
  <text class="text" x="468" y="845">subject, artifact_id, created_at</text>

  <path class="line" d="M 370 152 L 450 152" />
  <text class="label" x="392" y="118">1:1</text>

  <path class="line" d="M 370 214 L 410 214 L 410 352 L 450 352" />
  <text class="label" x="386" y="292">1:1</text>

  <path class="line" d="M 370 184 L 640 184 L 640 184 L 910 184" />
  <text class="label" x="650" y="150">1:N</text>

  <path class="line" d="M 370 222 L 650 222 L 650 452 L 910 452" />
  <text class="label" x="660" y="320">1:N</text>

  <path class="line" d="M 1160 315 L 1160 365" />
  <text class="label" x="1176" y="328">1:N</text>

  <path class="line" d="M 1110 595 L 1110 685" />
  <text class="label" x="1122" y="622">1:0..1</text>

  <path class="line" d="M 370 440 L 910 440" />
  <text class="label" x="626" y="408">1:1</text>

  <path class="line" d="M 210 285 L 210 700" />
  <text class="label" x="222" y="492">1:N</text>

  <path class="line" d="M 370 792 L 450 792" />
  <text class="label" x="394" y="758">1:N</text>
</svg>
"""


def build_api_spec_yaml() -> str:
    return f"""openapi: 3.0.3
info:
  title: {AppSettings.PROJECT_TITLE} API
  version: "1.0.0"
  description: Core API surface for the MAD-II placement portal submission.
servers:
  - url: http://127.0.0.1:8001
paths:
  /api/health:
    get:
      summary: Health check
      responses:
        "200":
          description: Application is reachable
  /api/auth/me:
    get:
      summary: Fetch current session state
      responses:
        "200":
          description: Authentication state returned
  /api/auth/login:
    post:
      summary: Login for admin, company, or student
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/LoginRequest"
      responses:
        "200":
          description: Logged in successfully
        "401":
          description: Invalid credentials
        "403":
          description: Role or approval restriction failed
  /api/auth/logout:
    post:
      summary: Logout current session
      responses:
        "200":
          description: Logged out
  /api/auth/register/student:
    post:
      summary: Self-register a student
      responses:
        "201":
          description: Student registration created
  /api/auth/register/company:
    post:
      summary: Register a company profile pending admin approval
      responses:
        "201":
          description: Company registration created
  /api/admin/dashboard:
    get:
      summary: Admin dashboard with search, counts, applications, reports, and placements
      parameters:
        - in: query
          name: student_q
          schema:
            type: string
        - in: query
          name: company_q
          schema:
            type: string
      responses:
        "200":
          description: Admin dashboard payload
  /api/admin/companies/{{user_id}}/approval:
    post:
      summary: Approve or reject a company
      responses:
        "200":
          description: Company approval updated
  /api/admin/users/{{user_id}}/account-status:
    post:
      summary: Activate, deactivate, or blacklist a student/company account
      responses:
        "200":
          description: Account status updated
  /api/admin/drives/{{drive_id}}/status:
    post:
      summary: Approve, close, or reject a placement drive
      responses:
        "200":
          description: Drive status updated
  /api/admin/jobs/run-daily-reminders:
    post:
      summary: Trigger the daily reminder job
      responses:
        "202":
          description: Background job queued
  /api/admin/jobs/run-monthly-report:
    post:
      summary: Trigger the monthly admin report job
      responses:
        "202":
          description: Background job queued
  /api/company/dashboard:
    get:
      summary: Company dashboard with drives, applications, placements, notifications, and exports
      responses:
        "200":
          description: Company dashboard payload
  /api/company/drives:
    post:
      summary: Create a placement drive
      responses:
        "201":
          description: Drive created in pending state
  /api/company/drives/{{drive_id}}/status:
    post:
      summary: Close or reopen a drive
      responses:
        "200":
          description: Drive status updated
  /api/company/applications/{{application_id}}/status:
    post:
      summary: Shortlist, offer, place, or reject an application
      responses:
        "200":
          description: Application status updated
  /api/company/applications/{{application_id}}/interview-schedule:
    post:
      summary: Create or update an interview schedule
      responses:
        "200":
          description: Interview schedule saved
  /api/company/exports/history:
    post:
      summary: Trigger asynchronous company-history export
      responses:
        "202":
          description: Export job queued
  /api/student/dashboard:
    get:
      summary: Student dashboard with cached job listings, applications, placements, notifications, and exports
      parameters:
        - in: query
          name: company_q
          schema:
            type: string
        - in: query
          name: title_q
          schema:
            type: string
        - in: query
          name: skill_q
          schema:
            type: string
      responses:
        "200":
          description: Student dashboard payload
  /api/student/profile:
    post:
      summary: Update student profile fields
      responses:
        "200":
          description: Profile updated
  /api/student/applications:
    post:
      summary: Apply to an approved placement drive
      responses:
        "201":
          description: Application created
        "409":
          description: Duplicate application prevented
  /api/student/applications/{{application_id}}/offer-letter:
    get:
      summary: Download a dummy offer letter or placement confirmation
      responses:
        "200":
          description: Offer artifact downloaded
  /api/student/exports/applications:
    post:
      summary: Trigger asynchronous student application export
      responses:
        "202":
          description: Export job queued
components:
  schemas:
    LoginRequest:
      type: object
      required: [role, email, password]
      properties:
        role:
          type: string
          enum: [admin, company, student]
        email:
          type: string
        password:
          type: string
"""
