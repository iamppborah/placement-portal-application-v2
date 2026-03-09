from pathlib import Path

from flask import Flask, jsonify, render_template

from backend.routes.admin import admin_api
from backend.routes.auth import auth_api
from backend.routes.company import company_api
from backend.routes.main import main_api
from backend.routes.student import student_api
from backend.config import Config
from backend.extensions import cache, db
from backend.project_settings import AppSettings
from backend.services.auth import load_current_user
from backend.services.bootstrap import bootstrap_database, register_cli_commands


def create_app(config_object=Config):
    app = Flask(
        __name__,
        template_folder=str(AppSettings.TEMPLATES_DIR),
        static_folder=str(AppSettings.STATIC_DIR),
        static_url_path="/static",
    )
    app.config.from_object(config_object)

    ensure_database_parent_dir(app.config["SQLALCHEMY_DATABASE_URI"])
    ensure_runtime_dirs(app)

    db.init_app(app)
    cache.init_app(app)
    from backend.celery_app import init_celery

    init_celery(app)
    app.before_request(load_current_user)

    register_blueprints(app)
    register_error_handlers(app)
    register_cli_commands(app)

    if not app.config.get("TESTING", False):
        with app.app_context():
            bootstrap_database()

    return app


def register_blueprints(app) -> None:
    @app.get("/")
    def index():
        return render_template(
            "index.html",
            app_name=app.config["APP_NAME"],
            admin_email=app.config["ADMIN_EMAIL"],
            admin_password=app.config["ADMIN_PASSWORD"],
        )

    app.register_blueprint(main_api)
    app.register_blueprint(auth_api)
    app.register_blueprint(admin_api)
    app.register_blueprint(company_api)
    app.register_blueprint(student_api)


def register_error_handlers(app) -> None:
    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(500)
    def internal_error(_error):
        return jsonify({"error": "Internal server error"}), 500


def ensure_database_parent_dir(database_uri: str) -> None:
    if not database_uri.startswith("sqlite:///"):
        return

    database_path = Path(database_uri.replace("sqlite:///", ""))
    database_path.parent.mkdir(parents=True, exist_ok=True)


def ensure_runtime_dirs(app) -> None:
    Path(app.config["GENERATED_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["REPORTS_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["EXPORTS_DIR"]).mkdir(parents=True, exist_ok=True)
