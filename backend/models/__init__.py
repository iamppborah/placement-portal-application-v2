from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum

from werkzeug.security import check_password_hash, generate_password_hash

from backend.extensions import db


def utc_now() -> datetime:
    return datetime.now(UTC)


class UserRole(str, Enum):
    ADMIN = "admin"
    COMPANY = "company"
    STUDENT = "student"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class AccountStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    BLACKLISTED = "blacklisted"


class DriveStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    CLOSED = "closed"


class ApplicationStatus(str, Enum):
    APPLIED = "applied"
    SHORTLISTED = "shortlisted"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"
    PLACED = "placed"


class PlacementStatus(str, Enum):
    ACTIVE = "active"
    WITHDRAWN = "withdrawn"


class NotificationChannel(str, Enum):
    EMAIL = "email"
    CHAT = "chat"
    IN_APP = "in_app"


class NotificationType(str, Enum):
    DAILY_REMINDER = "daily_reminder"
    MONTHLY_REPORT = "monthly_report"
    EXPORT_READY = "export_ready"


class ArtifactType(str, Enum):
    MONTHLY_ADMIN_REPORT = "monthly_admin_report"
    STUDENT_APPLICATION_EXPORT = "student_application_export"
    COMPANY_HISTORY_EXPORT = "company_history_export"


class ArtifactStatus(str, Enum):
    READY = "ready"
    FAILED = "failed"


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(UserRole, name="user_role"), nullable=False, index=True)
    approval_status = db.Column(
        db.Enum(ApprovalStatus, name="approval_status"),
        nullable=False,
        default=ApprovalStatus.APPROVED,
    )
    account_status = db.Column(
        db.Enum(AccountStatus, name="account_status"),
        nullable=False,
        default=AccountStatus.ACTIVE,
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    company_profile = db.relationship(
        "CompanyProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    student_profile = db.relationship(
        "StudentProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    placement_drives = db.relationship(
        "PlacementDrive",
        back_populates="company",
        foreign_keys="PlacementDrive.company_id",
        cascade="all, delete-orphan",
    )
    applications = db.relationship(
        "Application",
        back_populates="student",
        foreign_keys="Application.student_id",
        cascade="all, delete-orphan",
    )
    placements_as_student = db.relationship(
        "Placement",
        back_populates="student",
        foreign_keys="Placement.student_id",
    )
    placements_as_company = db.relationship(
        "Placement",
        back_populates="company",
        foreign_keys="Placement.company_id",
    )
    notifications = db.relationship(
        "NotificationLog",
        back_populates="recipient",
        cascade="all, delete-orphan",
        foreign_keys="NotificationLog.recipient_user_id",
    )
    generated_artifacts = db.relationship(
        "GeneratedArtifact",
        back_populates="owner",
        cascade="all, delete-orphan",
        foreign_keys="GeneratedArtifact.owner_user_id",
    )

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)


class CompanyProfile(db.Model):
    __tablename__ = "company_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    company_name = db.Column(db.String(160), nullable=False, unique=True, index=True)
    industry = db.Column(db.String(120), nullable=True, index=True)
    location = db.Column(db.String(120), nullable=True)
    website = db.Column(db.String(255), nullable=True)
    hr_contact_name = db.Column(db.String(120), nullable=True)
    hr_contact_email = db.Column(db.String(255), nullable=True)
    hr_contact_phone = db.Column(db.String(20), nullable=True)
    about_company = db.Column(db.Text, nullable=True)

    user = db.relationship("User", back_populates="company_profile")


class StudentProfile(db.Model):
    __tablename__ = "student_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    student_identifier = db.Column(db.String(40), nullable=False, unique=True, index=True)
    department = db.Column(db.String(120), nullable=True)
    program = db.Column(db.String(120), nullable=True)
    graduation_year = db.Column(db.Integer, nullable=True)
    cgpa = db.Column(db.Numeric(4, 2), nullable=True)
    skills = db.Column(db.Text, nullable=True)
    resume_filename = db.Column(db.String(255), nullable=True)
    experience_summary = db.Column(db.Text, nullable=True)

    user = db.relationship("User", back_populates="student_profile")


class PlacementDrive(db.Model):
    __tablename__ = "placement_drives"

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    job_description = db.Column(db.Text, nullable=False)
    eligibility_criteria = db.Column(db.Text, nullable=True)
    skills_required = db.Column(db.Text, nullable=True)
    experience_required = db.Column(db.String(120), nullable=True)
    salary_package = db.Column(db.String(120), nullable=True)
    benefits = db.Column(db.Text, nullable=True)
    location = db.Column(db.String(120), nullable=True)
    application_deadline = db.Column(db.Date, nullable=False)
    status = db.Column(
        db.Enum(DriveStatus, name="drive_status"),
        nullable=False,
        default=DriveStatus.PENDING,
        index=True,
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    company = db.relationship("User", back_populates="placement_drives", foreign_keys=[company_id])
    applications = db.relationship(
        "Application",
        back_populates="drive",
        cascade="all, delete-orphan",
    )
    placements = db.relationship("Placement", back_populates="drive")


class Application(db.Model):
    __tablename__ = "applications"
    __table_args__ = (
        db.UniqueConstraint("student_id", "drive_id", name="uq_application_student_drive"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    drive_id = db.Column(
        db.Integer,
        db.ForeignKey("placement_drives.id"),
        nullable=False,
        index=True,
    )
    status = db.Column(
        db.Enum(ApplicationStatus, name="application_status"),
        nullable=False,
        default=ApplicationStatus.APPLIED,
        index=True,
    )
    feedback = db.Column(db.Text, nullable=True)
    applied_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    last_updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    student = db.relationship("User", back_populates="applications", foreign_keys=[student_id])
    drive = db.relationship("PlacementDrive", back_populates="applications")
    interview_schedule = db.relationship(
        "InterviewSchedule",
        back_populates="application",
        uselist=False,
        cascade="all, delete-orphan",
    )
    placement = db.relationship(
        "Placement",
        back_populates="application",
        uselist=False,
    )


class InterviewSchedule(db.Model):
    __tablename__ = "interview_schedules"

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(
        db.Integer,
        db.ForeignKey("applications.id"),
        nullable=False,
        unique=True,
    )
    scheduled_for = db.Column(db.DateTime(timezone=True), nullable=False)
    mode = db.Column(db.String(40), nullable=True)
    meeting_link = db.Column(db.String(255), nullable=True)
    interviewer_name = db.Column(db.String(120), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    application = db.relationship("Application", back_populates="interview_schedule")


class Placement(db.Model):
    __tablename__ = "placements"

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(
        db.Integer,
        db.ForeignKey("applications.id"),
        nullable=False,
        unique=True,
    )
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    company_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    drive_id = db.Column(
        db.Integer,
        db.ForeignKey("placement_drives.id"),
        nullable=False,
        index=True,
    )
    position_title = db.Column(db.String(160), nullable=False)
    salary_package = db.Column(db.String(120), nullable=True)
    joining_date = db.Column(db.Date, nullable=True)
    status = db.Column(
        db.Enum(PlacementStatus, name="placement_status"),
        nullable=False,
        default=PlacementStatus.ACTIVE,
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    application = db.relationship("Application", back_populates="placement")
    student = db.relationship("User", back_populates="placements_as_student", foreign_keys=[student_id])
    company = db.relationship("User", back_populates="placements_as_company", foreign_keys=[company_id])
    drive = db.relationship("PlacementDrive", back_populates="placements")


class GeneratedArtifact(db.Model):
    __tablename__ = "generated_artifacts"

    id = db.Column(db.Integer, primary_key=True)
    owner_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    artifact_type = db.Column(
        db.Enum(ArtifactType, name="artifact_type"),
        nullable=False,
        index=True,
    )
    status = db.Column(
        db.Enum(ArtifactStatus, name="artifact_status"),
        nullable=False,
        default=ArtifactStatus.READY,
        index=True,
    )
    title = db.Column(db.String(160), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    mime_type = db.Column(db.String(120), nullable=False, default="text/plain")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    owner = db.relationship("User", back_populates="generated_artifacts", foreign_keys=[owner_user_id])
    notifications = db.relationship("NotificationLog", back_populates="artifact")


class NotificationLog(db.Model):
    __tablename__ = "notification_logs"

    id = db.Column(db.Integer, primary_key=True)
    recipient_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    artifact_id = db.Column(db.Integer, db.ForeignKey("generated_artifacts.id"), nullable=True, index=True)
    channel = db.Column(
        db.Enum(NotificationChannel, name="notification_channel"),
        nullable=False,
        default=NotificationChannel.IN_APP,
        index=True,
    )
    notification_type = db.Column(
        db.Enum(NotificationType, name="notification_type"),
        nullable=False,
        index=True,
    )
    subject = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    recipient = db.relationship("User", back_populates="notifications", foreign_keys=[recipient_user_id])
    artifact = db.relationship("GeneratedArtifact", back_populates="notifications")


__all__ = [
    "AccountStatus",
    "Application",
    "ApplicationStatus",
    "ApprovalStatus",
    "CompanyProfile",
    "DriveStatus",
    "InterviewSchedule",
    "ArtifactStatus",
    "ArtifactType",
    "GeneratedArtifact",
    "NotificationChannel",
    "NotificationLog",
    "NotificationType",
    "Placement",
    "PlacementDrive",
    "PlacementStatus",
    "StudentProfile",
    "User",
    "UserRole",
]
