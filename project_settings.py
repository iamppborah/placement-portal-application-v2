from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class AppSettings:
    APP_NAME = "Placement Portal Application V2"
    API_PREFIX = "/api"

    SECRET_KEY = "dev-secret-key-change-me"

    INSTANCE_DIR = BASE_DIR / "instance"
    DATABASE_PATH = INSTANCE_DIR / "placement_portal_v2.sqlite3"
    DATABASE_URI = f"sqlite:///{DATABASE_PATH}"

    ADMIN_NAME = "Placement Admin"
    ADMIN_EMAIL = "admin@placement-v2.local"
    ADMIN_PASSWORD = "admin123"

    HOST = "127.0.0.1"
    PORT = 8001
    DEBUG = False
