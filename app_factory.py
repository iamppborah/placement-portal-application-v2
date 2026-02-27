from pathlib import Path

from flask import Flask, jsonify

from api.main import main_api
from config import Config
from extensions import db
from services.bootstrap import bootstrap_database, register_cli_commands


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    ensure_database_parent_dir(app.config["SQLALCHEMY_DATABASE_URI"])

    db.init_app(app)

    register_blueprints(app)
    register_error_handlers(app)
    register_cli_commands(app)

    if not app.config.get("TESTING", False):
        with app.app_context():
            bootstrap_database()

    return app


def register_blueprints(app) -> None:
    app.register_blueprint(main_api)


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
