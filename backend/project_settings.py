from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]


class AppSettings:
    APP_NAME = "Placement Portal Application V2"
    API_PREFIX = "/api"

    BACKEND_DIR = BASE_DIR / "backend"
    FRONTEND_DIR = BASE_DIR / "frontend"
    FRONTEND_SRC_DIR = FRONTEND_DIR / "src"
    TEMPLATES_DIR = FRONTEND_DIR / "templates"
    STATIC_DIR = FRONTEND_SRC_DIR

    SECRET_KEY = "dev-secret-key-change-me"

    INSTANCE_DIR = BASE_DIR / "instance"
    DATABASE_PATH = INSTANCE_DIR / "placement_portal_v2.sqlite3"
    DATABASE_URI = f"sqlite:///{DATABASE_PATH}"
    GENERATED_DIR = INSTANCE_DIR / "generated"
    REPORTS_DIR = GENERATED_DIR / "reports"
    EXPORTS_DIR = GENERATED_DIR / "exports"

    ADMIN_NAME = "Placement Admin"
    ADMIN_EMAIL = "admin@placement-v2.local"
    ADMIN_PASSWORD = "admin123"

    REDIS_URL = "redis://127.0.0.1:6379/0"
    CELERY_BROKER_URL = REDIS_URL
    CELERY_RESULT_BACKEND = REDIS_URL
    CELERY_TASK_ALWAYS_EAGER = False
    CELERY_TASK_STORE_EAGER_RESULT = True
    CELERY_TIMEZONE = "Asia/Kolkata"
    DAILY_REMINDER_HOUR = 9
    DAILY_REMINDER_MINUTE = 0
    MONTHLY_REPORT_HOUR = 8
    MONTHLY_REPORT_MINUTE = 0
    REMINDER_LOOKAHEAD_DAYS = 3
    CACHE_BACKEND = "redis"
    CACHE_REDIS_URL = REDIS_URL
    CACHE_KEY_PREFIX = "placement_portal_v2"
    CACHE_DEFAULT_TIMEOUT_SECONDS = 300
    SEARCH_CACHE_TIMEOUT_SECONDS = 240
    JOB_LISTING_CACHE_TIMEOUT_SECONDS = 180

    HOST = "127.0.0.1"
    PORT = 8001
    DEBUG = False
