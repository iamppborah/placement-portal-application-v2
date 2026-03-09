from flask import Blueprint, current_app, jsonify


main_api = Blueprint("main_api", __name__, url_prefix="/api")


@main_api.get("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "service": current_app.config["APP_NAME"],
        }
    )
