import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app_factory import create_app
from backend.extensions import db
from backend.services.bootstrap import bootstrap_database


def build_test_config(tmp_path):
    database_path = tmp_path / "test.sqlite3"
    generated_dir = tmp_path / "generated"

    class TestConfig:
        TESTING = True
        SECRET_KEY = "test-secret-key"
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{database_path}"
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        APP_NAME = "Placement Portal Application V2"
        API_PREFIX = "/api"
        GENERATED_DIR = generated_dir
        REPORTS_DIR = generated_dir / "reports"
        EXPORTS_DIR = generated_dir / "exports"
        ADMIN_NAME = "Placement Admin"
        ADMIN_EMAIL = "admin@placement-v2.local"
        ADMIN_PASSWORD = "admin123"
        REDIS_URL = "redis://127.0.0.1:6379/15"
        CELERY_BROKER_URL = "memory://"
        CELERY_RESULT_BACKEND = "cache+memory://"
        CELERY_TASK_ALWAYS_EAGER = True
        CELERY_TASK_STORE_EAGER_RESULT = False
        CELERY_TIMEZONE = "Asia/Kolkata"
        DAILY_REMINDER_HOUR = 9
        DAILY_REMINDER_MINUTE = 0
        MONTHLY_REPORT_HOUR = 8
        MONTHLY_REPORT_MINUTE = 0
        REMINDER_LOOKAHEAD_DAYS = 3
        CACHE_BACKEND = "memory"
        CACHE_REDIS_URL = "redis://127.0.0.1:6379/15"
        CACHE_KEY_PREFIX = "placement_portal_v2_test"
        CACHE_DEFAULT_TIMEOUT_SECONDS = 300
        SEARCH_CACHE_TIMEOUT_SECONDS = 240
        JOB_LISTING_CACHE_TIMEOUT_SECONDS = 180

    return TestConfig


@pytest.fixture()
def app(tmp_path):
    app = create_app(build_test_config(tmp_path))
    with app.app_context():
        bootstrap_database()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()
