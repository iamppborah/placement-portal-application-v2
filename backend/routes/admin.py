from pathlib import Path

from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from flask import Blueprint, g, jsonify, request, send_file

from backend.extensions import db
from backend.models import (
    AccountStatus,
    Application,
    ArtifactType,
    GeneratedArtifact,
    NotificationLog,
    Placement,
    ApprovalStatus,
    CompanyProfile,
    DriveStatus,
    PlacementDrive,
    StudentProfile,
    User,
    UserRole,
)
from backend.services.auth import api_login_required
from backend.services.cache import (
    invalidate_admin_company_search_cache,
    invalidate_admin_student_search_cache,
    invalidate_student_job_listing_cache,
    load_cached_admin_company_results,
    load_cached_admin_student_results,
)
from backend.services.serializers import (
    serialize_application,
    serialize_drive,
    serialize_generated_artifact,
    serialize_notification,
    serialize_placement,
    serialize_user,
)


admin_api = Blueprint("admin_api", __name__, url_prefix="/api/admin")


@admin_api.get("/dashboard")
@api_login_required(UserRole.ADMIN)
def dashboard():
    student_query = (request.args.get("student_q") or "").strip()
    company_query = (request.args.get("company_q") or "").strip()

    pending_companies = (
        User.query.filter_by(role=UserRole.COMPANY, approval_status=ApprovalStatus.PENDING)
        .order_by(User.created_at.desc())
        .all()
    )
    students = load_cached_admin_student_results(
        student_query,
        lambda: [serialize_user(student) for student in build_student_query(student_query).all()],
    )
    companies = load_cached_admin_company_results(
        company_query,
        lambda: [serialize_user(company) for company in build_company_query(company_query).all()],
    )
    drives = (
        PlacementDrive.query.options(
            joinedload(PlacementDrive.company).joinedload(User.company_profile),
            joinedload(PlacementDrive.applications),
        )
        .order_by(PlacementDrive.created_at.desc())
        .all()
    )
    applications = (
        Application.query.options(
            joinedload(Application.student).joinedload(User.student_profile),
            joinedload(Application.drive)
            .joinedload(PlacementDrive.company)
            .joinedload(User.company_profile),
            joinedload(Application.placement)
            .joinedload(Placement.student)
            .joinedload(User.student_profile),
            joinedload(Application.placement)
            .joinedload(Placement.company)
            .joinedload(User.company_profile),
            joinedload(Application.placement).joinedload(Placement.drive),
        )
        .order_by(Application.applied_at.desc())
        .all()
    )
    placements = (
        Placement.query.options(
            joinedload(Placement.student).joinedload(User.student_profile),
            joinedload(Placement.company).joinedload(User.company_profile),
            joinedload(Placement.drive),
        )
        .order_by(Placement.created_at.desc())
        .all()
    )
    notifications = (
        NotificationLog.query.options(
            joinedload(NotificationLog.artifact),
        )
        .filter_by(recipient_user_id=g.current_user.id)
        .order_by(NotificationLog.created_at.desc())
        .limit(10)
        .all()
    )
    reports = (
        GeneratedArtifact.query.filter_by(
            owner_user_id=g.current_user.id,
            artifact_type=ArtifactType.MONTHLY_ADMIN_REPORT,
        )
        .order_by(GeneratedArtifact.created_at.desc())
        .limit(10)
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
            "filters": {
                "student_q": student_query,
                "company_q": company_query,
            },
            "pending_companies": [serialize_user(company) for company in pending_companies],
            "students": students,
            "companies": companies,
            "drives": [serialize_drive(drive) for drive in drives],
            "applications": [serialize_application(application) for application in applications],
            "placements": [serialize_placement(placement) for placement in placements],
            "notifications": [serialize_notification(notification) for notification in notifications],
            "reports": [serialize_generated_artifact(report) for report in reports],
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
    invalidate_admin_company_search_cache()
    invalidate_student_job_listing_cache()

    return jsonify(
        {
            "message": f"Company {action}d successfully.",
            "company": serialize_user(company),
        }
    )


@admin_api.post("/users/<int:user_id>/account-status")
@api_login_required(UserRole.ADMIN)
def update_user_account_status(user_id: int):
    user = User.query.filter(
        User.id == user_id,
        User.role.in_([UserRole.COMPANY, UserRole.STUDENT]),
    ).first()
    if user is None:
        return jsonify({"error": "User not found."}), 404

    payload = request.get_json(silent=True) or {}
    action = (payload.get("action") or "").strip().lower()
    mapping = {
        "activate": AccountStatus.ACTIVE,
        "deactivate": AccountStatus.INACTIVE,
        "blacklist": AccountStatus.BLACKLISTED,
    }
    if action not in mapping:
        return jsonify({"error": "Action must be activate, deactivate, or blacklist."}), 400

    user.account_status = mapping[action]
    db.session.commit()
    if user.role == UserRole.COMPANY:
        invalidate_admin_company_search_cache()
        invalidate_student_job_listing_cache()
    else:
        invalidate_admin_student_search_cache()

    return jsonify(
        {
            "message": f"User {action}d successfully.",
            "user": serialize_user(user),
        }
    )


@admin_api.delete("/companies/<int:user_id>")
@api_login_required(UserRole.ADMIN)
def delete_company(user_id: int):
    company = User.query.filter_by(id=user_id, role=UserRole.COMPANY).first()
    if company is None:
        return jsonify({"error": "Company not found."}), 404

    if company.placement_drives:
        return jsonify({"error": "Company cannot be removed once drives exist."}), 409

    db.session.delete(company)
    db.session.commit()
    invalidate_admin_company_search_cache()
    invalidate_student_job_listing_cache()
    return jsonify({"message": "Company profile removed successfully."}), 200


@admin_api.delete("/students/<int:user_id>")
@api_login_required(UserRole.ADMIN)
def delete_student(user_id: int):
    student = User.query.filter_by(id=user_id, role=UserRole.STUDENT).first()
    if student is None:
        return jsonify({"error": "Student not found."}), 404

    if student.applications or student.placements_as_student:
        return jsonify({"error": "Student cannot be removed once application history exists."}), 409

    db.session.delete(student)
    db.session.commit()
    invalidate_admin_student_search_cache()
    return jsonify({"message": "Student removed successfully."}), 200


@admin_api.post("/drives/<int:drive_id>/status")
@api_login_required(UserRole.ADMIN)
def update_drive_status(drive_id: int):
    drive = PlacementDrive.query.options(
        joinedload(PlacementDrive.company).joinedload(User.company_profile),
        joinedload(PlacementDrive.applications),
    ).filter_by(id=drive_id).first()
    if drive is None:
        return jsonify({"error": "Placement drive not found."}), 404

    payload = request.get_json(silent=True) or {}
    action = (payload.get("action") or "").strip().lower()
    mapping = {
        "approve": DriveStatus.APPROVED,
        "close": DriveStatus.CLOSED,
        "reject": DriveStatus.CLOSED,
    }
    if action not in mapping:
        return jsonify({"error": "Action must be approve, close, or reject."}), 400

    drive.status = mapping[action]
    db.session.commit()
    invalidate_student_job_listing_cache()

    return jsonify(
        {
            "message": "Placement drive updated successfully.",
            "drive": serialize_drive(drive),
        }
    )


@admin_api.delete("/drives/<int:drive_id>")
@api_login_required(UserRole.ADMIN)
def delete_drive(drive_id: int):
    drive = PlacementDrive.query.options(joinedload(PlacementDrive.applications)).filter_by(id=drive_id).first()
    if drive is None:
        return jsonify({"error": "Placement drive not found."}), 404

    if drive.applications:
        return jsonify({"error": "Drive cannot be removed once applications exist."}), 409

    db.session.delete(drive)
    db.session.commit()
    invalidate_student_job_listing_cache()
    return jsonify({"message": "Placement drive removed successfully."}), 200


@admin_api.delete("/applications/<int:application_id>")
@api_login_required(UserRole.ADMIN)
def delete_application(application_id: int):
    application = Application.query.filter_by(id=application_id).first()
    if application is None:
        return jsonify({"error": "Application not found."}), 404

    db.session.delete(application)
    db.session.commit()
    return jsonify({"message": "Application removed successfully."}), 200


@admin_api.post("/jobs/run-daily-reminders")
@api_login_required(UserRole.ADMIN)
def run_daily_reminders_job():
    from backend.jobs.tasks import send_daily_deadline_reminders

    result = send_daily_deadline_reminders.delay()
    return jsonify({"message": "Daily reminder job triggered.", "task_id": result.id}), 202


@admin_api.post("/jobs/run-monthly-report")
@api_login_required(UserRole.ADMIN)
def run_monthly_report_job():
    from backend.jobs.tasks import generate_monthly_admin_report

    result = generate_monthly_admin_report.delay()
    return jsonify({"message": "Monthly report job triggered.", "task_id": result.id}), 202


@admin_api.get("/reports/<int:artifact_id>/download")
@api_login_required(UserRole.ADMIN)
def download_report(artifact_id: int):
    report = GeneratedArtifact.query.filter_by(
        id=artifact_id,
        owner_user_id=g.current_user.id,
        artifact_type=ArtifactType.MONTHLY_ADMIN_REPORT,
    ).first()
    if report is None:
        return jsonify({"error": "Report not found."}), 404

    return send_file(Path(report.file_path), mimetype=report.mime_type, as_attachment=True, download_name=report.file_name)


def build_student_query(search_text: str):
    query = User.query.options(joinedload(User.student_profile)).filter_by(role=UserRole.STUDENT)
    if not search_text:
        return query.order_by(User.created_at.desc())

    like_value = f"%{search_text.lower()}%"
    return (
        query.join(StudentProfile)
        .filter(
            or_(
                db.func.lower(User.full_name).like(like_value),
                db.func.lower(User.email).like(like_value),
                db.func.lower(db.func.coalesce(User.phone, "")).like(like_value),
                db.func.lower(StudentProfile.student_identifier).like(like_value),
            )
        )
        .order_by(User.created_at.desc())
    )


def build_company_query(search_text: str):
    query = User.query.options(joinedload(User.company_profile)).filter_by(role=UserRole.COMPANY)
    if not search_text:
        return query.order_by(User.created_at.desc())

    like_value = f"%{search_text.lower()}%"
    return (
        query.join(CompanyProfile)
        .filter(
            or_(
                db.func.lower(User.full_name).like(like_value),
                db.func.lower(User.email).like(like_value),
                db.func.lower(db.func.coalesce(User.phone, "")).like(like_value),
                db.func.lower(CompanyProfile.company_name).like(like_value),
                db.func.lower(db.func.coalesce(CompanyProfile.industry, "")).like(like_value),
            )
        )
        .order_by(User.created_at.desc())
    )
