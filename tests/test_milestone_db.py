from datetime import UTC, date, datetime

from backend.extensions import db
from backend.models import (
    Application,
    ApplicationStatus,
    ApprovalStatus,
    CompanyProfile,
    DriveStatus,
    InterviewSchedule,
    Placement,
    PlacementDrive,
    PlacementStatus,
    StudentProfile,
    User,
    UserRole,
)


def test_bootstrap_creates_seeded_admin_and_health_route(app, client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"

    with app.app_context():
        admin = User.query.filter_by(role=UserRole.ADMIN).first()
        assert admin is not None
        assert admin.email == app.config["ADMIN_EMAIL"]
        assert admin.check_password(app.config["ADMIN_PASSWORD"])


def test_core_relationships_cover_drive_application_interview_and_placement(app):
    with app.app_context():
        company_user = User(
            full_name="Acme Hiring Team",
            email="company@test.local",
            role=UserRole.COMPANY,
            approval_status=ApprovalStatus.APPROVED,
        )
        company_user.set_password("company123")
        company_user.company_profile = CompanyProfile(
            company_name="Acme Technologies",
            industry="Software",
            location="Bengaluru",
            website="https://acme.example",
            hr_contact_name="Riya HR",
            hr_contact_email="riya.hr@acme.example",
        )

        student_user = User(
            full_name="Aman Student",
            email="student@test.local",
            role=UserRole.STUDENT,
        )
        student_user.set_password("student123")
        student_user.student_profile = StudentProfile(
            student_identifier="STU2001",
            department="CSE",
            program="BTech",
            graduation_year=2026,
            cgpa=8.55,
            skills="Python, Vue, Flask",
        )

        db.session.add_all([company_user, student_user])
        db.session.flush()

        drive = PlacementDrive(
            company_id=company_user.id,
            title="Backend Engineer",
            job_description="Build APIs and async workflows",
            eligibility_criteria="CSE, CGPA > 7.0",
            skills_required="Python, Flask, SQL",
            experience_required="0-1 years",
            salary_package="12 LPA",
            benefits="Health insurance",
            location="Remote",
            application_deadline=date(2026, 4, 1),
            status=DriveStatus.APPROVED,
        )
        db.session.add(drive)
        db.session.flush()

        application = Application(
            student_id=student_user.id,
            drive_id=drive.id,
            status=ApplicationStatus.INTERVIEW,
        )
        db.session.add(application)
        db.session.flush()

        interview = InterviewSchedule(
            application_id=application.id,
            scheduled_for=datetime(2026, 4, 5, 10, 0, 0, tzinfo=UTC),
            mode="virtual",
            meeting_link="https://meet.example/interview",
        )
        placement = Placement(
            application_id=application.id,
            student_id=student_user.id,
            company_id=company_user.id,
            drive_id=drive.id,
            position_title=drive.title,
            salary_package=drive.salary_package,
            joining_date=date(2026, 7, 1),
            status=PlacementStatus.ACTIVE,
        )
        db.session.add_all([interview, placement])
        db.session.commit()

        assert company_user.company_profile.company_name == "Acme Technologies"
        assert student_user.student_profile.student_identifier == "STU2001"
        assert company_user.placement_drives[0].title == "Backend Engineer"
        assert student_user.applications[0].drive.title == "Backend Engineer"
        assert application.interview_schedule.mode == "virtual"
        assert application.placement.position_title == "Backend Engineer"
        assert placement.company.company_profile.company_name == "Acme Technologies"
