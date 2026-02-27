import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app_factory import create_app
from extensions import db
from services.bootstrap import bootstrap_database


def build_test_config(tmp_path):
    database_path = tmp_path / "test.sqlite3"

    class TestConfig:
        TESTING = True
        SECRET_KEY = "test-secret-key"
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{database_path}"
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        APP_NAME = "Placement Portal Application V2"
        API_PREFIX = "/api"
        ADMIN_NAME = "Placement Admin"
        ADMIN_EMAIL = "admin@placement-v2.local"
        ADMIN_PASSWORD = "admin123"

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
