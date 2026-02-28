from flask import Blueprint, jsonify, g

from models import UserRole
from services.auth import api_login_required
from services.serializers import serialize_user


student_api = Blueprint("student_api", __name__, url_prefix="/api/student")


@student_api.get("/dashboard")
@api_login_required(UserRole.STUDENT)
def dashboard():
    student = g.current_user
    return jsonify(
        {
            "user": serialize_user(student),
            "summary": {
                "application_count": len(student.applications),
                "placement_count": len(student.placements_as_student),
            },
        }
    )
