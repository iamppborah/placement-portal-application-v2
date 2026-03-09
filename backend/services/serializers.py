from backend.models import (
    Application,
    GeneratedArtifact,
    InterviewSchedule,
    NotificationLog,
    Placement,
    PlacementDrive,
    User,
    UserRole,
)


def serialize_user(user: User) -> dict:
    payload = {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role.value,
        "approval_status": user.approval_status.value,
        "account_status": user.account_status.value,
    }

    if user.role == UserRole.COMPANY and user.company_profile is not None:
        payload["company_profile"] = {
            "company_name": user.company_profile.company_name,
            "industry": user.company_profile.industry,
            "location": user.company_profile.location,
            "website": user.company_profile.website,
            "hr_contact_name": user.company_profile.hr_contact_name,
            "hr_contact_email": user.company_profile.hr_contact_email,
            "hr_contact_phone": user.company_profile.hr_contact_phone,
        }
    elif user.role == UserRole.STUDENT and user.student_profile is not None:
        payload["student_profile"] = {
            "student_identifier": user.student_profile.student_identifier,
            "department": user.student_profile.department,
            "program": user.student_profile.program,
            "graduation_year": user.student_profile.graduation_year,
            "cgpa": float(user.student_profile.cgpa) if user.student_profile.cgpa is not None else None,
            "skills": user.student_profile.skills,
            "resume_filename": user.student_profile.resume_filename,
            "experience_summary": user.student_profile.experience_summary,
        }

    return payload


def serialize_drive(drive: PlacementDrive) -> dict:
    company_name = None
    industry = None
    if drive.company and drive.company.company_profile is not None:
        company_name = drive.company.company_profile.company_name
        industry = drive.company.company_profile.industry

    return {
        "id": drive.id,
        "title": drive.title,
        "job_description": drive.job_description,
        "eligibility_criteria": drive.eligibility_criteria,
        "skills_required": drive.skills_required,
        "experience_required": drive.experience_required,
        "salary_package": drive.salary_package,
        "benefits": drive.benefits,
        "location": drive.location,
        "application_deadline": drive.application_deadline.isoformat(),
        "status": drive.status.value,
        "company_id": drive.company_id,
        "company_name": company_name,
        "industry": industry,
        "applicant_count": len(drive.applications),
    }


def serialize_interview_schedule(schedule: InterviewSchedule | None) -> dict | None:
    if schedule is None:
        return None

    return {
        "id": schedule.id,
        "scheduled_for": schedule.scheduled_for.isoformat(),
        "mode": schedule.mode,
        "meeting_link": schedule.meeting_link,
        "interviewer_name": schedule.interviewer_name,
        "notes": schedule.notes,
    }


def serialize_placement(placement: Placement | None) -> dict | None:
    if placement is None:
        return None

    student_identifier = None
    student_name = None
    if placement.student and placement.student.student_profile is not None:
        student_identifier = placement.student.student_profile.student_identifier
        student_name = placement.student.full_name

    company_name = None
    if placement.company and placement.company.company_profile is not None:
        company_name = placement.company.company_profile.company_name

    return {
        "id": placement.id,
        "application_id": placement.application_id,
        "student_id": placement.student_id,
        "student_name": student_name,
        "student_identifier": student_identifier,
        "company_id": placement.company_id,
        "company_name": company_name,
        "drive_id": placement.drive_id,
        "drive_title": placement.drive.title if placement.drive else None,
        "position_title": placement.position_title,
        "salary_package": placement.salary_package,
        "joining_date": placement.joining_date.isoformat() if placement.joining_date else None,
        "status": placement.status.value,
        "created_at": placement.created_at.isoformat(),
    }


def serialize_generated_artifact(artifact: GeneratedArtifact | None) -> dict | None:
    if artifact is None:
        return None

    return {
        "id": artifact.id,
        "owner_user_id": artifact.owner_user_id,
        "artifact_type": artifact.artifact_type.value,
        "status": artifact.status.value,
        "title": artifact.title,
        "file_name": artifact.file_name,
        "mime_type": artifact.mime_type,
        "created_at": artifact.created_at.isoformat(),
        "completed_at": artifact.completed_at.isoformat(),
    }


def serialize_notification(notification: NotificationLog | None) -> dict | None:
    if notification is None:
        return None

    return {
        "id": notification.id,
        "recipient_user_id": notification.recipient_user_id,
        "channel": notification.channel.value,
        "notification_type": notification.notification_type.value,
        "subject": notification.subject,
        "message": notification.message,
        "created_at": notification.created_at.isoformat(),
        "artifact": serialize_generated_artifact(notification.artifact),
    }


def serialize_application(application: Application) -> dict:
    student_name = application.student.full_name if application.student else None
    student_identifier = None
    student_phone = None
    student_email = None
    student_skills = None
    if application.student and application.student.student_profile is not None:
        student_identifier = application.student.student_profile.student_identifier
        student_phone = application.student.phone
        student_email = application.student.email
        student_skills = application.student.student_profile.skills

    return {
        "id": application.id,
        "status": application.status.value,
        "feedback": application.feedback,
        "applied_at": application.applied_at.isoformat(),
        "student_id": application.student_id,
        "student_name": student_name,
        "student_identifier": student_identifier,
        "student_phone": student_phone,
        "student_email": student_email,
        "student_skills": student_skills,
        "drive_id": application.drive_id,
        "drive_title": application.drive.title if application.drive else None,
        "drive_status": application.drive.status.value if application.drive else None,
        "company_name": (
            application.drive.company.company_profile.company_name
            if application.drive and application.drive.company and application.drive.company.company_profile
            else None
        ),
        "interview_schedule": serialize_interview_schedule(application.interview_schedule),
        "placement": serialize_placement(application.placement),
    }
