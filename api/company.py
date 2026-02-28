from flask import Blueprint, jsonify, g

from services.auth import api_login_required
from services.serializers import serialize_user
from models import UserRole


company_api = Blueprint("company_api", __name__, url_prefix="/api/company")


@company_api.get("/dashboard")
@api_login_required(UserRole.COMPANY, company_must_be_approved=True)
def dashboard():
    company = g.current_user
    return jsonify(
        {
            "user": serialize_user(company),
            "summary": {
                "drive_count": len(company.placement_drives),
                "applicant_count": sum(len(drive.applications) for drive in company.placement_drives),
            },
        }
    )
