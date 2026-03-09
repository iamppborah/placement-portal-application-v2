from __future__ import annotations

import csv
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from flask import current_app
from sqlalchemy.orm import joinedload

from backend.celery_app import celery_app
from backend.extensions import db
from backend.models import (
    AccountStatus,
    Application,
    ApprovalStatus,
    ArtifactType,
    CompanyProfile,
    DriveStatus,
    Placement,
    PlacementDrive,
    User,
    UserRole,
    NotificationChannel,
    NotificationType,
)
from backend.services.job_support import create_generated_artifact, create_notification


@celery_app.task(name="backend.jobs.tasks.send_daily_deadline_reminders")
def send_daily_deadline_reminders() -> dict:
    today = date.today()
    deadline_end = today + timedelta(days=current_app.config["REMINDER_LOOKAHEAD_DAYS"])

    upcoming_drives = (
        PlacementDrive.query.options(joinedload(PlacementDrive.company).joinedload(User.company_profile))
        .join(User, PlacementDrive.company_id == User.id)
        .filter(
            PlacementDrive.status == DriveStatus.APPROVED,
            PlacementDrive.application_deadline >= today,
            PlacementDrive.application_deadline <= deadline_end,
            User.role == UserRole.COMPANY,
            User.approval_status == ApprovalStatus.APPROVED,
            User.account_status == AccountStatus.ACTIVE,
        )
        .order_by(PlacementDrive.application_deadline.asc())
        .all()
    )
    if not upcoming_drives:
        return {"notifications": 0}

    drive_map = {drive.id: drive for drive in upcoming_drives}
    drive_ids = list(drive_map.keys())
    student_ids_by_drive: dict[int, set[int]] = {drive_id: set() for drive_id in drive_ids}
    for application in Application.query.filter(Application.drive_id.in_(drive_ids)).all():
        student_ids_by_drive[application.drive_id].add(application.student_id)

    notifications_sent = 0
    students = User.query.options(joinedload(User.student_profile)).filter_by(
        role=UserRole.STUDENT,
        account_status=AccountStatus.ACTIVE,
    )
    for student in students:
        eligible_drives = [
            drive
            for drive in upcoming_drives
            if student.id not in student_ids_by_drive[drive.id]
        ]
        if not eligible_drives:
            continue

        drive_summary = ", ".join(
            f"{drive.title} ({drive.application_deadline.isoformat()})" for drive in eligible_drives[:3]
        )
        extra_count = len(eligible_drives) - 3
        if extra_count > 0:
            drive_summary = f"{drive_summary} and {extra_count} more"

        create_notification(
            recipient_user_id=student.id,
            notification_type=NotificationType.DAILY_REMINDER,
            channel=NotificationChannel.CHAT,
            subject="Daily reminder: upcoming placement deadlines",
            message=f"Upcoming approved drives: {drive_summary}.",
        )
        notifications_sent += 1

    db.session.commit()
    return {"notifications": notifications_sent}


@celery_app.task(name="backend.jobs.tasks.generate_monthly_admin_report")
def generate_monthly_admin_report() -> dict:
    admin = User.query.filter_by(role=UserRole.ADMIN).first()
    if admin is None:
        return {"report_created": False}

    report_month_start, report_month_end = previous_month_window()

    drives_count = PlacementDrive.query.filter(
        PlacementDrive.created_at >= report_month_start,
        PlacementDrive.created_at < report_month_end,
    ).count()
    applications_count = Application.query.filter(
        Application.applied_at >= report_month_start,
        Application.applied_at < report_month_end,
    ).count()
    placements_count = Placement.query.filter(
        Placement.created_at >= report_month_start,
        Placement.created_at < report_month_end,
    ).count()

    top_companies = (
        db.session.query(CompanyProfile.company_name, db.func.count(Placement.id))
        .join(User, CompanyProfile.user_id == User.id)
        .join(Placement, Placement.company_id == User.id)
        .filter(Placement.created_at >= report_month_start, Placement.created_at < report_month_end)
        .group_by(CompanyProfile.company_name)
        .order_by(db.func.count(Placement.id).desc(), CompanyProfile.company_name.asc())
        .all()
    )

    report_title = f"Monthly Placement Activity Report - {report_month_start.strftime('%B %Y')}"
    report_html = render_monthly_report_html(
        title=report_title,
        drives_count=drives_count,
        applications_count=applications_count,
        placements_count=placements_count,
        top_companies=top_companies,
    )
    file_name = f"monthly_activity_report_{report_month_start.strftime('%Y_%m')}.html"
    output_path = Path(current_app.config["REPORTS_DIR"]) / file_name
    output_path.write_text(report_html, encoding="utf-8")

    artifact = create_generated_artifact(
        owner_user_id=admin.id,
        artifact_type=ArtifactType.MONTHLY_ADMIN_REPORT,
        title=report_title,
        file_name=file_name,
        file_path=output_path,
        mime_type="text/html",
    )
    create_notification(
        recipient_user_id=admin.id,
        notification_type=NotificationType.MONTHLY_REPORT,
        channel=NotificationChannel.EMAIL,
        subject=report_title,
        message="The monthly activity report has been generated and is ready for download.",
        artifact=artifact,
    )
    db.session.commit()
    return {"report_created": True, "artifact_id": artifact.id}


@celery_app.task(name="backend.jobs.tasks.export_student_application_history")
def export_student_application_history(student_id: int) -> dict:
    student = User.query.options(joinedload(User.student_profile)).filter_by(id=student_id, role=UserRole.STUDENT).first()
    if student is None or student.student_profile is None:
        return {"export_created": False}

    applications = (
        Application.query.options(
            joinedload(Application.drive).joinedload(PlacementDrive.company).joinedload(User.company_profile),
            joinedload(Application.interview_schedule),
            joinedload(Application.placement),
        )
        .filter_by(student_id=student_id)
        .order_by(Application.applied_at.desc())
        .all()
    )

    file_name = f"student_applications_{student.student_profile.student_identifier.lower()}_{timestamp_suffix()}.csv"
    output_path = Path(current_app.config["EXPORTS_DIR"]) / file_name
    with output_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(
            [
                "Student ID",
                "Company Name",
                "Drive Title",
                "Application Status",
                "Applied At",
                "Interview Scheduled For",
                "Placement Status",
            ]
        )
        for application in applications:
            writer.writerow(
                [
                    student.student_profile.student_identifier,
                    (
                        application.drive.company.company_profile.company_name
                        if application.drive and application.drive.company and application.drive.company.company_profile
                        else ""
                    ),
                    application.drive.title if application.drive else "",
                    application.status.value,
                    application.applied_at.isoformat(),
                    (
                        application.interview_schedule.scheduled_for.isoformat()
                        if application.interview_schedule
                        else ""
                    ),
                    application.placement.status.value if application.placement else "",
                ]
            )

    artifact = create_generated_artifact(
        owner_user_id=student.id,
        artifact_type=ArtifactType.STUDENT_APPLICATION_EXPORT,
        title="Student application history export",
        file_name=file_name,
        file_path=output_path,
        mime_type="text/csv",
    )
    create_notification(
        recipient_user_id=student.id,
        notification_type=NotificationType.EXPORT_READY,
        subject="Application history export is ready",
        message="Your placement application history export has been generated.",
        artifact=artifact,
    )
    db.session.commit()
    return {"export_created": True, "artifact_id": artifact.id}


@celery_app.task(name="backend.jobs.tasks.export_company_history")
def export_company_history(company_id: int) -> dict:
    company = User.query.options(joinedload(User.company_profile)).filter_by(id=company_id, role=UserRole.COMPANY).first()
    if company is None or company.company_profile is None:
        return {"export_created": False}

    applications = (
        Application.query.options(
            joinedload(Application.student).joinedload(User.student_profile),
            joinedload(Application.drive),
            joinedload(Application.placement),
        )
        .join(PlacementDrive, Application.drive_id == PlacementDrive.id)
        .filter(PlacementDrive.company_id == company_id)
        .order_by(Application.applied_at.desc())
        .all()
    )

    file_name = f"company_history_{company.company_profile.company_name.lower().replace(' ', '_')}_{timestamp_suffix()}.csv"
    output_path = Path(current_app.config["EXPORTS_DIR"]) / file_name
    with output_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(
            [
                "Company Name",
                "Student ID",
                "Student Name",
                "Drive Title",
                "Application Status",
                "Applied At",
                "Placement Status",
                "Joining Date",
            ]
        )
        for application in applications:
            writer.writerow(
                [
                    company.company_profile.company_name,
                    (
                        application.student.student_profile.student_identifier
                        if application.student and application.student.student_profile
                        else ""
                    ),
                    application.student.full_name if application.student else "",
                    application.drive.title if application.drive else "",
                    application.status.value,
                    application.applied_at.isoformat(),
                    application.placement.status.value if application.placement else "",
                    application.placement.joining_date.isoformat()
                    if application.placement and application.placement.joining_date
                    else "",
                ]
            )

    artifact = create_generated_artifact(
        owner_user_id=company.id,
        artifact_type=ArtifactType.COMPANY_HISTORY_EXPORT,
        title="Company application and placement export",
        file_name=file_name,
        file_path=output_path,
        mime_type="text/csv",
    )
    create_notification(
        recipient_user_id=company.id,
        notification_type=NotificationType.EXPORT_READY,
        subject="Company export is ready",
        message="Your applicant and placement history export has been generated.",
        artifact=artifact,
    )
    db.session.commit()
    return {"export_created": True, "artifact_id": artifact.id}


def previous_month_window() -> tuple[datetime, datetime]:
    now = datetime.now(UTC)
    current_month_start = datetime(now.year, now.month, 1, tzinfo=UTC)
    previous_month_end = current_month_start
    previous_month_day = current_month_start - timedelta(days=1)
    previous_month_start = datetime(previous_month_day.year, previous_month_day.month, 1, tzinfo=UTC)
    return previous_month_start, previous_month_end


def render_monthly_report_html(
    *,
    title: str,
    drives_count: int,
    applications_count: int,
    placements_count: int,
    top_companies,
) -> str:
    company_rows = "".join(
        f"<li>{company_name}: {placement_count} placements</li>"
        for company_name, placement_count in top_companies
    ) or "<li>No placements recorded during this month.</li>"
    return f"""
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <title>{title}</title>
  </head>
  <body>
    <h1>{title}</h1>
    <p>Drives conducted: <strong>{drives_count}</strong></p>
    <p>Student applications: <strong>{applications_count}</strong></p>
    <p>Students selected/placed: <strong>{placements_count}</strong></p>
    <h2>Top companies</h2>
    <ul>{company_rows}</ul>
  </body>
</html>
""".strip()


def timestamp_suffix() -> str:
    return datetime.now(UTC).strftime("%Y%m%d%H%M%S")
