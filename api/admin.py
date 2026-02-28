from flask import Blueprint, jsonify, request

from extensions import db
from models import Application, ApprovalStatus, PlacementDrive, User, UserRole
from services.auth import api_login_required
from services.serializers import serialize_user


admin_api = Blueprint("admin_api", __name__, url_prefix="/api/admin")


@admin_api.get("/dashboard")
@api_login_required(UserRole.ADMIN)
def dashboard():
    pending_companies = (
        User.query.filter_by(role=UserRole.COMPANY, approval_status=ApprovalStatus.PENDING)
        .order_by(User.created_at.desc())
        .all()
    )

    return jsonify(
        {
            "counts": {
                "students": User.query.filter_by(role=UserRole.STUDENT).count(),
                "companies": User.query.filter_by(role=UserRole.COMPANY).count(),
                "applications": Application.query.count(),
                "placement_drives": PlacementDrive.query.count(),
            },
            "pending_companies": [serialize_user(company) for company in pending_companies],
        }
    )


@admin_api.post("/companies/<int:user_id>/approval")
@api_login_required(UserRole.ADMIN)
def update_company_approval(user_id: int):
    company = User.query.filter_by(id=user_id, role=UserRole.COMPANY).first()
    if company is None:
        return jsonify({"error": "Company not found."}), 404

    payload = request.get_json(silent=True) or {}
    action = (payload.get("action") or "").strip().lower()
    if action not in {"approve", "reject"}:
        return jsonify({"error": "Action must be approve or reject."}), 400

    company.approval_status = (
        ApprovalStatus.APPROVED if action == "approve" else ApprovalStatus.REJECTED
    )
    db.session.commit()

    return jsonify(
        {
            "message": f"Company {action}d successfully.",
            "company": serialize_user(company),
        }
    )
