# Placement Portal Application V2

Minimal Flask API + Vue entry-shell implementation for the MAD-II Placement Portal Application V2.

Current scope:

- Flask API foundation
- SQLAlchemy models and relationships
- programmatic SQLite database creation
- seeded admin bootstrap path
- session-based authentication and role-aware API protection
- admin dashboard management for companies, students, drives, and applications
- company dashboard workflow for job postings, applicants, interview scheduling, and status updates
- student dashboard workflow for profile updates, approved job search, applications, and offer downloads
- placement tracking with placement history, final-stage status changes, and shared visibility across roles
- Celery background jobs for reminders, monthly reports, and async CSV exports with Redis-backed configuration
- Redis-backed caching for admin search and student job-listing APIs with explicit expiry and invalidation
- minimal Vue-on-CDN entry shell for admin, company, and student flows
- verification tests for Milestone 1 through Milestone 8

## Project Layout

- `frontend/src` contains the Vue entry script served by Flask
- `frontend/templates` contains the single HTML entry template
- `backend/routes` contains the Flask API blueprints
- `backend/models` contains the SQLAlchemy models
- `backend/services` contains auth, bootstrap, serialization, and job-support helpers
- `backend/jobs` contains Celery task definitions
- `backend/cache_store.py` contains the cache backend and namespace versioning
- `backend/app.py` contains the backend runtime entrypoint
- root `app.py` and `celery_worker.py` are thin launchers for simple local commands

## Run Locally

```bash
uv sync
uv run python app.py
```

Background job processes for Milestone 7:

```bash
redis-server
uv run celery -A celery_worker.celery_app worker --beat --loglevel=info
```

Open the app at:

```text
http://127.0.0.1:8001/
```

The API health endpoint is available at:

```text
http://127.0.0.1:8001/api/health
```
