from flask import Blueprint, current_app, jsonify


main_api = Blueprint("main_api", __name__)


@main_api.get("/")
def root():
    return jsonify(
        {
            "service": current_app.config["APP_NAME"],
            "message": "Backend API is running.",
        }
    )


@main_api.get("/api/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "service": current_app.config["APP_NAME"],
        }
    )
