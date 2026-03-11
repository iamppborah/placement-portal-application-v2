import sys
from pathlib import Path
from threading import Thread

import pytest
from werkzeug.serving import make_server

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app_factory import create_app
from backend.extensions import db
from backend.services.bootstrap import bootstrap_database


def pytest_addoption(parser):
    parser.addoption(
        "--headed",
        action="store_true",
        default=False,
        help="Run browser UI tests in headed mode.",
    )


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


@pytest.fixture()
def live_server(app):
    server = make_server("127.0.0.1", 0, app, threaded=True)
    port = server.socket.getsockname()[1]
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)


@pytest.fixture(scope="session")
def playwright_driver():
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as driver:
        yield driver


@pytest.fixture()
def browser(playwright_driver, pytestconfig):
    browser = playwright_driver.chromium.launch(
        headless=not pytestconfig.getoption("--headed"),
        args=["--no-sandbox"],
    )
    try:
        yield browser
    finally:
        browser.close()


@pytest.fixture()
def page(browser, live_server):
    context = browser.new_context(base_url=live_server, accept_downloads=True)
    page = context.new_page()
    page.set_default_timeout(10000)
    try:
        yield page
    finally:
        context.close()
