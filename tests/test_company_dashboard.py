from datetime import date

from backend.extensions import db
from backend.models import Application, ApplicationStatus, DriveStatus, PlacementDrive, User


def login(client, role, email, password):
    return client.post(
        "/api/auth/login",
        json={
            "role": role,
            "email": email,
            "password": password,
        },
    )


def register_student(client, **overrides):
    payload = {
        "full_name": "Dev Student",
        "student_identifier": "STU5100",
        "email": "dev.student@test.local",
        "phone": "9999911111",
        "department": "CSE",
        "program": "BS",
        "graduation_year": "2026",
        "cgpa": "8.70",
        "skills": "Flask, Vue, SQL",
        "experience_summary": "Built internal tools and course projects.",
        "password": "student123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/student", json=payload)


def register_company(client, **overrides):
    payload = {
        "company_name": "Orbit Labs",
        "email": "hr@orbit.test.local",
        "phone": "9888800000",
        "industry": "Product",
        "location": "Chennai",
        "website": "https://orbit.example",
        "hr_contact_name": "Arun HR",
        "hr_contact_email": "arun.hr@orbit.example",
        "hr_contact_phone": "9888800000",
        "about_company": "Hiring full-stack engineers.",
        "password": "company123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/company", json=payload)


def test_company_dashboard_shell_contains_company_management_sections(client):
    response = client.get("/")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Create Job Posting" in body
    assert "Applicant Pipeline" in body
    assert "Schedule Interview" in body


def test_company_can_create_manage_drives_and_review_applicants(app, client):
    assert register_student(client).status_code == 201
    assert register_student(
        client,
        full_name="Nina Student",
        student_identifier="STU5101",
        email="nina.student@test.local",
        phone="9999922222",
    ).status_code == 201
    assert register_company(client).status_code == 201

    response = login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    assert response.status_code == 200

    with app.app_context():
        company = User.query.filter_by(email="hr@orbit.test.local").first()
        student_one = User.query.filter_by(email="dev.student@test.local").first()
        student_two = User.query.filter_by(email="nina.student@test.local").first()

        assert company is not None
        assert student_one is not None
        assert student_two is not None

        company_id = company.id
        student_one_id = student_one.id
        student_two_id = student_two.id

    response = client.post(f"/api/admin/companies/{company_id}/approval", json={"action": "approve"})
    assert response.status_code == 200

    client.post("/api/auth/logout")

    response = login(client, "company", "hr@orbit.test.local", "company123")
    assert response.status_code == 200

    response = client.post(
        "/api/company/drives",
        json={
            "title": "Full Stack Engineer",
            "job_description": "Build web products and internal tooling.",
            "eligibility_criteria": "BS students with strong fundamentals",
            "skills_required": "Flask, Vue, SQLite",
            "experience_required": "0-2 years",
            "salary_package": "11 LPA",
            "benefits": "Remote stipend",
            "location": "Remote",
            "application_deadline": "2026-04-25",
        },
    )
    assert response.status_code == 201
    assert response.get_json()["drive"]["status"] == "pending"

    with app.app_context():
        drive = PlacementDrive.query.filter_by(company_id=company_id, title="Full Stack Engineer").first()
        assert drive is not None
        drive_id = drive.id

        application_one = Application(
            student_id=student_one_id,
            drive_id=drive_id,
            status=ApplicationStatus.APPLIED,
        )
        application_two = Application(
            student_id=student_two_id,
            drive_id=drive_id,
            status=ApplicationStatus.APPLIED,
        )
        db.session.add_all([application_one, application_two])
        db.session.commit()

        application_one_id = application_one.id
        application_two_id = application_two.id

    response = client.get("/api/company/dashboard")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["summary"] == {
        "drive_count": 1,
        "applicant_count": 2,
        "shortlisted_candidate_count": 0,
    }
    assert len(payload["drives"]) == 1
    assert len(payload["applications"]) == 2

    response = client.post(
        f"/api/company/applications/{application_one_id}/status",
        json={"action": "shortlist", "feedback": "Strong technical fit."},
    )
    assert response.status_code == 200
    assert response.get_json()["application"]["status"] == "shortlisted"
    assert response.get_json()["application"]["feedback"] == "Strong technical fit."

    response = client.post(
        f"/api/company/applications/{application_one_id}/interview-schedule",
        json={
            "scheduled_for": "2026-04-30T10:30",
            "mode": "Online",
            "meeting_link": "https://meet.example/orbit",
            "interviewer_name": "Priya Manager",
            "notes": "System design round.",
        },
    )
    assert response.status_code == 200
    assert response.get_json()["application"]["status"] == "interview"
    assert response.get_json()["application"]["interview_schedule"]["mode"] == "Online"

    response = client.post(
        f"/api/company/applications/{application_one_id}/status",
        json={"action": "selected", "feedback": "Proceed to offer."},
    )
    assert response.status_code == 200
    assert response.get_json()["application"]["status"] == "offer"

    response = client.post(
        f"/api/company/applications/{application_two_id}/status",
        json={"action": "reject", "feedback": "Profile not aligned to the role."},
    )
    assert response.status_code == 200
    assert response.get_json()["application"]["status"] == "rejected"

    response = client.post(f"/api/company/drives/{drive_id}/status", json={"action": "close"})
    assert response.status_code == 200
    assert response.get_json()["drive"]["status"] == "closed"

    response = client.post(f"/api/company/drives/{drive_id}/status", json={"action": "reopen"})
    assert response.status_code == 200
    assert response.get_json()["drive"]["status"] == "pending"

    response = client.get("/api/company/dashboard")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["summary"] == {
        "drive_count": 1,
        "applicant_count": 2,
        "shortlisted_candidate_count": 1,
    }
    assert payload["drives"][0]["status"] == "pending"

    applications_by_id = {application["id"]: application for application in payload["applications"]}
    assert applications_by_id[application_one_id]["status"] == "offer"
    assert applications_by_id[application_one_id]["interview_schedule"]["interviewer_name"] == "Priya Manager"
    assert applications_by_id[application_two_id]["status"] == "rejected"

    with app.app_context():
        drive = db.session.get(PlacementDrive, drive_id)
        application_one = db.session.get(Application, application_one_id)
        application_two = db.session.get(Application, application_two_id)

        assert drive is not None
        assert drive.status == DriveStatus.PENDING
        assert drive.application_deadline == date(2026, 4, 25)
        assert application_one is not None
        assert application_one.status == ApplicationStatus.OFFER
        assert application_one.interview_schedule is not None
        assert application_two is not None
        assert application_two.status == ApplicationStatus.REJECTED
