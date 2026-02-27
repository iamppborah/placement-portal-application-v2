# Placement Portal Application V2

Backend foundation for the MAD-II Placement Portal Application V2.

Current scope:

- Flask API foundation
- SQLAlchemy models and relationships
- programmatic SQLite database creation
- seeded admin bootstrap path
- initial tests for Milestone 1

## Run Locally

```bash
uv sync
uv run python app.py
```

The health endpoint is available at:

```text
http://127.0.0.1:8001/api/health
```
