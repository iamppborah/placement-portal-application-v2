from __future__ import annotations

from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path

from flask import Blueprint, g, jsonify, request, send_file
from sqlalchemy.orm import joinedload

from backend.extensions import db
from backend.models import (
    AccountStatus,
    Application,
    ApplicationStatus,
    ArtifactType,
    GeneratedArtifact,
    NotificationLog,
    Placement,
    ApprovalStatus,
    CompanyProfile,
    DriveStatus,
    PlacementDrive,
    User,
    UserRole,
)
from backend.services.auth import api_login_required
from backend.services.cache import invalidate_admin_student_search_cache, load_cached_student_job_listings
from backend.services.serializers import (
    serialize_application,
    serialize_drive,
    serialize_generated_artifact,
    serialize_notification,
    serialize_placement,
    serialize_user,
)


student_api = Blueprint("student_api", __name__, url_prefix="/api/student")


@student_api.get("/dashboard")
@api_login_required(UserRole.STUDENT)
def dashboard():
    student = User.query.options(joinedload(User.student_profile)).filter_by(id=g.current_user.id).first()
    company_query = (request.args.get("company_q") or "").strip()
    title_query = (request.args.get("title_q") or "").strip()
    skill_query = (request.args.get("skill_q") or "").strip()

    cached_drive_payloads = load_cached_student_job_listings(
        company_query,
        title_query,
        skill_query,
        lambda: [serialize_drive(drive) for drive in load_visible_drives(company_query, title_query, skill_query)],
    )
    applications = load_student_applications(g.current_user.id)
    placements = load_student_placements(g.current_user.id)
    applied_drive_ids = {application.drive_id for application in applications}

    serialized_drives = []
    for drive_payload in cached_drive_payloads:
        payload = dict(drive_payload)
        payload["has_applied"] = payload["id"] in applied_drive_ids
        serialized_drives.append(payload)

    serialized_applications = []
    for application in applications:
        payload = serialize_application(application)
        payload["can_download_offer_letter"] = application.status in {
            ApplicationStatus.OFFER,
            ApplicationStatus.PLACED,
        }
        serialized_applications.append(payload)

    return jsonify(
        {
            "user": serialize_user(student or g.current_user),
            "summary": {
                "available_drive_count": len(serialized_drives),
                "application_count": len(serialized_applications),
                "offer_count": sum(
                    application.status in {ApplicationStatus.OFFER, ApplicationStatus.PLACED}
                    for application in applications
                ),
            },
            "filters": {
                "company_q": company_query,
                "title_q": title_query,
                "skill_q": skill_query,
            },
            "available_drives": serialized_drives,
            "applications": serialized_applications,
            "placements": [serialize_placement(placement) for placement in placements],
            "notifications": [
                serialize_notification(notification)
                for notification in NotificationLog.query.options(joinedload(NotificationLog.artifact))
                .filter_by(recipient_user_id=g.current_user.id)
                .order_by(NotificationLog.created_at.desc())
                .limit(10)
                .all()
            ],
            "exports": [
                serialize_generated_artifact(artifact)
                for artifact in GeneratedArtifact.query.filter_by(
                    owner_user_id=g.current_user.id,
                    artifact_type=ArtifactType.STUDENT_APPLICATION_EXPORT,
                )
                .order_by(GeneratedArtifact.created_at.desc())
                .limit(10)
                .all()
            ],
        }
    )


@student_api.post("/profile")
@api_login_required(UserRole.STUDENT)
def update_profile():
    payload = request.get_json(silent=True) or {}
    student = User.query.options(joinedload(User.student_profile)).filter_by(id=g.current_user.id).first()
    if student is None or student.student_profile is None:
        return jsonify({"error": "Student profile not found."}), 404

    try:
        graduation_year = parse_optional_int(payload.get("graduation_year"), "Graduation year")
        cgpa = parse_optional_decimal(payload.get("cgpa"), "CGPA")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    full_name = (payload.get("full_name") or "").strip()
    if full_name:
        student.full_name = full_name

    phone = clean_optional(payload.get("phone"))
    if payload.get("phone") is not None:
        student.phone = phone

    student.student_profile.department = clean_optional(payload.get("department"))
    student.student_profile.program = clean_optional(payload.get("program"))
    student.student_profile.graduation_year = graduation_year
    student.student_profile.cgpa = cgpa
    student.student_profile.skills = clean_optional(payload.get("skills"))
    student.student_profile.resume_filename = clean_optional(payload.get("resume_filename"))
    student.student_profile.experience_summary = clean_optional(payload.get("experience_summary"))

    db.session.commit()
    invalidate_admin_student_search_cache()
    return jsonify({"message": "Student profile updated successfully.", "user": serialize_user(student)})


@student_api.post("/applications")
@api_login_required(UserRole.STUDENT)
def apply_to_drive():
    payload = request.get_json(silent=True) or {}
    drive_id = payload.get("drive_id")
    if not drive_id:
        return jsonify({"error": "Drive ID is required."}), 400

    drive = load_visible_drive(int(drive_id))
    if drive is None:
        return jsonify({"error": "Placement drive is not available for applications."}), 404

    existing = Application.query.filter_by(student_id=g.current_user.id, drive_id=drive.id).first()
    if existing is not None:
        return jsonify({"error": "You have already applied to this job posting."}), 409

    application = Application(student_id=g.current_user.id, drive_id=drive.id)
    db.session.add(application)
    db.session.commit()

    application = load_student_application(g.current_user.id, application.id)
    return jsonify({"message": "Application submitted successfully.", "application": serialize_application(application)}), 201


@student_api.get("/applications/<int:application_id>/offer-letter")
@api_login_required(UserRole.STUDENT)
def download_offer_letter(application_id: int):
    application = load_student_application(g.current_user.id, application_id)
    if application is None:
        return jsonify({"error": "Application not found."}), 404

    if application.status not in {ApplicationStatus.OFFER, ApplicationStatus.PLACED}:
        return jsonify({"error": "Offer letter is available only after offer or placement confirmation."}), 409

    company_name = application.drive.company.company_profile.company_name if application.drive and application.drive.company and application.drive.company.company_profile else "Company"
    title = application.drive.title if application.drive else "Role"
    label = "Placement Confirmation" if application.status == ApplicationStatus.PLACED else "Offer Letter"
    content = (
        f"{label}\n\n"
        f"Student: {application.student.full_name}\n"
        f"Student ID: {application.student.student_profile.student_identifier if application.student and application.student.student_profile else 'NA'}\n"
        f"Company: {company_name}\n"
        f"Role: {title}\n"
        f"Current Status: {application.status.value}\n"
        f"Feedback: {application.feedback or 'No feedback provided'}\n"
    )
    file_name = f"{label.lower().replace(' ', '_')}_{application.id}.txt"

    return send_file(
        BytesIO(content.encode("utf-8")),
        mimetype="text/plain",
        as_attachment=True,
        download_name=file_name,
    )


@student_api.post("/exports/applications")
@api_login_required(UserRole.STUDENT)
def trigger_student_application_export():
    from backend.jobs.tasks import export_student_application_history

    result = export_student_application_history.delay(g.current_user.id)
    return jsonify({"message": "Application export job triggered.", "task_id": result.id}), 202


@student_api.get("/exports/<int:artifact_id>/download")
@api_login_required(UserRole.STUDENT)
def download_student_export(artifact_id: int):
    artifact = GeneratedArtifact.query.filter_by(
        id=artifact_id,
        owner_user_id=g.current_user.id,
        artifact_type=ArtifactType.STUDENT_APPLICATION_EXPORT,
    ).first()
    if artifact is None:
        return jsonify({"error": "Export not found."}), 404

    return send_file(Path(artifact.file_path), mimetype=artifact.mime_type, as_attachment=True, download_name=artifact.file_name)


def load_visible_drives(company_query: str, title_query: str, skill_query: str) -> list[PlacementDrive]:
    query = (
        PlacementDrive.query.options(
            joinedload(PlacementDrive.company).joinedload(User.company_profile),
            joinedload(PlacementDrive.applications),
        )
        .join(User, PlacementDrive.company_id == User.id)
        .join(CompanyProfile, CompanyProfile.user_id == User.id)
        .filter(
            PlacementDrive.status == DriveStatus.APPROVED,
            User.role == UserRole.COMPANY,
            User.approval_status == ApprovalStatus.APPROVED,
            User.account_status == AccountStatus.ACTIVE,
        )
        .order_by(PlacementDrive.created_at.desc())
    )

    if company_query:
        like_value = f"%{company_query.lower()}%"
        query = query.filter(
            db.or_(
                db.func.lower(db.func.coalesce(CompanyProfile.company_name, "")).like(like_value),
                db.func.lower(db.func.coalesce(CompanyProfile.industry, "")).like(like_value),
            )
        )

    if title_query:
        query = query.filter(
            db.func.lower(db.func.coalesce(PlacementDrive.title, "")).like(f"%{title_query.lower()}%")
        )

    if skill_query:
        query = query.filter(
            db.func.lower(db.func.coalesce(PlacementDrive.skills_required, "")).like(f"%{skill_query.lower()}%")
        )

    return query.all()


def load_visible_drive(drive_id: int) -> PlacementDrive | None:
    return (
        PlacementDrive.query.options(
            joinedload(PlacementDrive.company).joinedload(User.company_profile),
            joinedload(PlacementDrive.applications),
        )
        .join(User, PlacementDrive.company_id == User.id)
        .filter(
            PlacementDrive.id == drive_id,
            PlacementDrive.status == DriveStatus.APPROVED,
            User.role == UserRole.COMPANY,
            User.approval_status == ApprovalStatus.APPROVED,
            User.account_status == AccountStatus.ACTIVE,
        )
        .first()
    )


def load_student_applications(student_id: int) -> list[Application]:
    return (
        Application.query.options(
            joinedload(Application.student).joinedload(User.student_profile),
            joinedload(Application.drive).joinedload(PlacementDrive.company).joinedload(User.company_profile),
            joinedload(Application.interview_schedule),
            joinedload(Application.placement)
            .joinedload(Placement.student)
            .joinedload(User.student_profile),
            joinedload(Application.placement)
            .joinedload(Placement.company)
            .joinedload(User.company_profile),
            joinedload(Application.placement).joinedload(Placement.drive),
        )
        .filter_by(student_id=student_id)
        .order_by(Application.applied_at.desc())
        .all()
    )


def load_student_application(student_id: int, application_id: int) -> Application | None:
    return (
        Application.query.options(
            joinedload(Application.student).joinedload(User.student_profile),
            joinedload(Application.drive).joinedload(PlacementDrive.company).joinedload(User.company_profile),
            joinedload(Application.interview_schedule),
            joinedload(Application.placement)
            .joinedload(Placement.student)
            .joinedload(User.student_profile),
            joinedload(Application.placement)
            .joinedload(Placement.company)
            .joinedload(User.company_profile),
            joinedload(Application.placement).joinedload(Placement.drive),
        )
        .filter_by(student_id=student_id, id=application_id)
        .first()
    )


def load_student_placements(student_id: int) -> list[Placement]:
    return (
        Placement.query.options(
            joinedload(Placement.student).joinedload(User.student_profile),
            joinedload(Placement.company).joinedload(User.company_profile),
            joinedload(Placement.drive),
        )
        .filter_by(student_id=student_id)
        .order_by(Placement.created_at.desc())
        .all()
    )


def parse_optional_int(value, field_label):
    text = str(value).strip() if value is not None else ""
    if not text:
        return None
    try:
        return int(text)
    except ValueError as exc:
        raise ValueError(f"{field_label} must be a valid integer.") from exc


def parse_optional_decimal(value, field_label):
    text = str(value).strip() if value is not None else ""
    if not text:
        return None
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"{field_label} must be a valid number.") from exc


def clean_optional(raw_value) -> str | None:
    if raw_value is None:
        return None

    cleaned = str(raw_value).strip()
    return cleaned or None
