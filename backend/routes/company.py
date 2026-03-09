from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path

from flask import Blueprint, g, jsonify, request, send_file
from sqlalchemy.orm import joinedload

from backend.extensions import db
from backend.models import (
    Application,
    ApplicationStatus,
    ArtifactType,
    DriveStatus,
    GeneratedArtifact,
    InterviewSchedule,
    NotificationLog,
    Placement,
    PlacementDrive,
    PlacementStatus,
    User,
    UserRole,
)
from backend.services.auth import api_login_required
from backend.services.cache import invalidate_student_job_listing_cache
from backend.services.serializers import (
    serialize_application,
    serialize_drive,
    serialize_generated_artifact,
    serialize_notification,
    serialize_placement,
    serialize_user,
)


company_api = Blueprint("company_api", __name__, url_prefix="/api/company")


@company_api.get("/dashboard")
@api_login_required(UserRole.COMPANY, company_must_be_approved=True)
def dashboard():
    company = User.query.options(joinedload(User.company_profile)).filter_by(id=g.current_user.id).first()
    drives = load_company_drives(g.current_user.id)
    applications = load_company_applications(g.current_user.id)
    placements = load_company_placements(g.current_user.id)

    return jsonify(
        {
            "user": serialize_user(company or g.current_user),
            "summary": {
                "drive_count": len(drives),
                "applicant_count": len(applications),
                "shortlisted_candidate_count": sum(
                    application.status
                    in {
                        ApplicationStatus.SHORTLISTED,
                        ApplicationStatus.INTERVIEW,
                        ApplicationStatus.OFFER,
                        ApplicationStatus.PLACED,
                    }
                    for application in applications
                ),
            },
            "drives": [serialize_drive(drive) for drive in drives],
            "applications": [serialize_application(application) for application in applications],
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
                    artifact_type=ArtifactType.COMPANY_HISTORY_EXPORT,
                )
                .order_by(GeneratedArtifact.created_at.desc())
                .limit(10)
                .all()
            ],
        }
    )


@company_api.post("/drives")
@api_login_required(UserRole.COMPANY, company_must_be_approved=True)
def create_drive():
    payload = request.get_json(silent=True) or {}

    title = (payload.get("title") or "").strip()
    job_description = (payload.get("job_description") or "").strip()
    application_deadline = parse_required_date(payload.get("application_deadline"))

    if not title or not job_description or application_deadline is None:
        return jsonify({"error": "Title, job description, and application deadline are required."}), 400

    drive = PlacementDrive(
        company_id=g.current_user.id,
        title=title,
        job_description=job_description,
        eligibility_criteria=clean_optional(payload.get("eligibility_criteria")),
        skills_required=clean_optional(payload.get("skills_required")),
        experience_required=clean_optional(payload.get("experience_required")),
        salary_package=clean_optional(payload.get("salary_package")),
        benefits=clean_optional(payload.get("benefits")),
        location=clean_optional(payload.get("location")),
        application_deadline=application_deadline,
        status=DriveStatus.PENDING,
    )
    db.session.add(drive)
    db.session.commit()
    invalidate_student_job_listing_cache()

    drive = load_company_drive(g.current_user.id, drive.id)
    return jsonify({"message": "Placement drive created and sent for admin approval.", "drive": serialize_drive(drive)}), 201


@company_api.post("/drives/<int:drive_id>/status")
@api_login_required(UserRole.COMPANY, company_must_be_approved=True)
def update_drive_status(drive_id: int):
    drive = load_company_drive(g.current_user.id, drive_id)
    if drive is None:
        return jsonify({"error": "Placement drive not found."}), 404

    payload = request.get_json(silent=True) or {}
    action = (payload.get("action") or "").strip().lower()

    if action == "close":
        drive.status = DriveStatus.CLOSED
        message = "Placement drive closed successfully."
    elif action == "reopen":
        drive.status = DriveStatus.PENDING
        message = "Placement drive reopened and sent for admin approval."
    else:
        return jsonify({"error": "Action must be close or reopen."}), 400

    db.session.commit()
    invalidate_student_job_listing_cache()
    return jsonify({"message": message, "drive": serialize_drive(drive)})


@company_api.post("/applications/<int:application_id>/status")
@api_login_required(UserRole.COMPANY, company_must_be_approved=True)
def update_application_status(application_id: int):
    application = load_company_application(g.current_user.id, application_id)
    if application is None:
        return jsonify({"error": "Application not found."}), 404

    payload = request.get_json(silent=True) or {}
    action = (payload.get("action") or "").strip().lower()
    feedback = clean_optional(payload.get("feedback"))
    mapping = {
        "shortlist": ApplicationStatus.SHORTLISTED,
        "selected": ApplicationStatus.OFFER,
        "offer": ApplicationStatus.OFFER,
        "placed": ApplicationStatus.PLACED,
        "reject": ApplicationStatus.REJECTED,
    }
    if action not in mapping:
        return jsonify({"error": "Action must be shortlist, selected, offer, placed, or reject."}), 400

    application.status = mapping[action]
    application.feedback = feedback
    sync_placement_record(
        company_id=g.current_user.id,
        application=application,
        joining_date=parse_optional_date(payload.get("joining_date")),
    )
    db.session.commit()

    return jsonify(
        {
            "message": "Application status updated successfully.",
            "application": serialize_application(application),
        }
    )


@company_api.post("/exports/history")
@api_login_required(UserRole.COMPANY, company_must_be_approved=True)
def trigger_company_history_export():
    from backend.jobs.tasks import export_company_history

    result = export_company_history.delay(g.current_user.id)
    return jsonify({"message": "Company history export job triggered.", "task_id": result.id}), 202


@company_api.get("/exports/<int:artifact_id>/download")
@api_login_required(UserRole.COMPANY, company_must_be_approved=True)
def download_company_export(artifact_id: int):
    artifact = GeneratedArtifact.query.filter_by(
        id=artifact_id,
        owner_user_id=g.current_user.id,
        artifact_type=ArtifactType.COMPANY_HISTORY_EXPORT,
    ).first()
    if artifact is None:
        return jsonify({"error": "Export not found."}), 404

    return send_file(Path(artifact.file_path), mimetype=artifact.mime_type, as_attachment=True, download_name=artifact.file_name)


@company_api.post("/applications/<int:application_id>/interview-schedule")
@api_login_required(UserRole.COMPANY, company_must_be_approved=True)
def upsert_interview_schedule(application_id: int):
    application = load_company_application(g.current_user.id, application_id)
    if application is None:
        return jsonify({"error": "Application not found."}), 404

    payload = request.get_json(silent=True) or {}
    scheduled_for = parse_required_datetime(payload.get("scheduled_for"))
    if scheduled_for is None:
        return jsonify({"error": "A valid interview date and time is required."}), 400

    if application.interview_schedule is None:
        application.interview_schedule = InterviewSchedule(
            scheduled_for=scheduled_for,
            mode=clean_optional(payload.get("mode")),
            meeting_link=clean_optional(payload.get("meeting_link")),
            interviewer_name=clean_optional(payload.get("interviewer_name")),
            notes=clean_optional(payload.get("notes")),
        )
    else:
        application.interview_schedule.scheduled_for = scheduled_for
        application.interview_schedule.mode = clean_optional(payload.get("mode"))
        application.interview_schedule.meeting_link = clean_optional(payload.get("meeting_link"))
        application.interview_schedule.interviewer_name = clean_optional(payload.get("interviewer_name"))
        application.interview_schedule.notes = clean_optional(payload.get("notes"))

    application.status = ApplicationStatus.INTERVIEW
    db.session.commit()

    return jsonify(
        {
            "message": "Interview schedule saved successfully.",
            "application": serialize_application(application),
        }
    )


def load_company_drives(company_id: int) -> list[PlacementDrive]:
    return (
        PlacementDrive.query.options(
            joinedload(PlacementDrive.company).joinedload(User.company_profile),
            joinedload(PlacementDrive.applications),
        )
        .filter_by(company_id=company_id)
        .order_by(PlacementDrive.created_at.desc())
        .all()
    )


def load_company_drive(company_id: int, drive_id: int) -> PlacementDrive | None:
    return (
        PlacementDrive.query.options(
            joinedload(PlacementDrive.company).joinedload(User.company_profile),
            joinedload(PlacementDrive.applications),
        )
        .filter_by(id=drive_id, company_id=company_id)
        .first()
    )


def load_company_applications(company_id: int) -> list[Application]:
    return (
        Application.query.options(
            joinedload(Application.student).joinedload(User.student_profile),
            joinedload(Application.drive).joinedload(PlacementDrive.company).joinedload(User.company_profile),
            joinedload(Application.interview_schedule),
            joinedload(Application.placement)
            .joinedload(Placement.student)
            .joinedload(User.student_profile),
            joinedload(Application.placement).joinedload(Placement.company).joinedload(User.company_profile),
            joinedload(Application.placement).joinedload(Placement.drive),
        )
        .join(PlacementDrive, Application.drive_id == PlacementDrive.id)
        .filter(PlacementDrive.company_id == company_id)
        .order_by(Application.applied_at.desc())
        .all()
    )


def load_company_application(company_id: int, application_id: int) -> Application | None:
    return (
        Application.query.options(
            joinedload(Application.student).joinedload(User.student_profile),
            joinedload(Application.drive).joinedload(PlacementDrive.company).joinedload(User.company_profile),
            joinedload(Application.interview_schedule),
            joinedload(Application.placement)
            .joinedload(Placement.student)
            .joinedload(User.student_profile),
            joinedload(Application.placement).joinedload(Placement.company).joinedload(User.company_profile),
            joinedload(Application.placement).joinedload(Placement.drive),
        )
        .join(PlacementDrive, Application.drive_id == PlacementDrive.id)
        .filter(Application.id == application_id, PlacementDrive.company_id == company_id)
        .first()
    )


def load_company_placements(company_id: int) -> list[Placement]:
    return (
        Placement.query.options(
            joinedload(Placement.student).joinedload(User.student_profile),
            joinedload(Placement.company).joinedload(User.company_profile),
            joinedload(Placement.drive),
        )
        .filter_by(company_id=company_id)
        .order_by(Placement.created_at.desc())
        .all()
    )


def sync_placement_record(company_id: int, application: Application, joining_date: date | None) -> None:
    if application.status == ApplicationStatus.PLACED:
        if application.placement is None:
            application.placement = Placement(
                student_id=application.student_id,
                company_id=company_id,
                drive_id=application.drive_id,
                position_title=application.drive.title if application.drive else "Placement Role",
                salary_package=application.drive.salary_package if application.drive else None,
                joining_date=joining_date,
                status=PlacementStatus.ACTIVE,
            )
            return

        application.placement.student_id = application.student_id
        application.placement.company_id = company_id
        application.placement.drive_id = application.drive_id
        application.placement.position_title = application.drive.title if application.drive else application.placement.position_title
        application.placement.salary_package = (
            application.drive.salary_package if application.drive else application.placement.salary_package
        )
        application.placement.joining_date = joining_date
        application.placement.status = PlacementStatus.ACTIVE
        return

    if application.placement is not None and application.placement.status == PlacementStatus.ACTIVE:
        application.placement.status = PlacementStatus.WITHDRAWN


def parse_required_date(raw_value: str | None) -> date | None:
    if raw_value is None:
        return None

    try:
        return date.fromisoformat(str(raw_value).strip())
    except ValueError:
        return None


def parse_required_datetime(raw_value: str | None) -> datetime | None:
    if raw_value is None:
        return None

    text = str(raw_value).strip()
    if not text:
        return None

    if text.endswith("Z"):
        text = text[:-1] + "+00:00"

    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)

    return parsed


def parse_optional_date(raw_value: str | None) -> date | None:
    if raw_value is None:
        return None

    text = str(raw_value).strip()
    if not text:
        return None

    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def clean_optional(raw_value) -> str | None:
    if raw_value is None:
        return None

    cleaned = str(raw_value).strip()
    return cleaned or None
