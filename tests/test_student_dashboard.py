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
        "full_name": "Ravi Student",
        "student_identifier": "STU6100",
        "email": "ravi.student@test.local",
        "phone": "9999933333",
        "department": "Data Science",
        "program": "BS",
        "graduation_year": "2026",
        "cgpa": "8.25",
        "skills": "Python, SQL, Analytics",
        "experience_summary": "Worked on analytics and automation projects.",
        "password": "student123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/student", json=payload)


def register_company(client, **overrides):
    payload = {
        "company_name": "Northstar Analytics",
        "email": "hr@northstar.test.local",
        "phone": "9777700000",
        "industry": "Analytics",
        "location": "Remote",
        "website": "https://northstar.example",
        "hr_contact_name": "Isha HR",
        "hr_contact_email": "isha.hr@northstar.example",
        "hr_contact_phone": "9777700000",
        "about_company": "Hiring data and product analysts.",
        "password": "company123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/company", json=payload)


def test_student_dashboard_shell_contains_student_workflow_sections(client):
    response = client.get("/")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Approved Job Postings" in body
    assert "Application History" in body
    assert "Resume Reference" in body


def test_student_can_update_profile_search_apply_track_status_and_download_offer(app, client):
    assert register_student(client).status_code == 201
    assert register_company(client).status_code == 201

    response = login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    assert response.status_code == 200

    with app.app_context():
        company = User.query.filter_by(email="hr@northstar.test.local").first()
        student = User.query.filter_by(email="ravi.student@test.local").first()

        assert company is not None
        assert student is not None

        company_id = company.id
        student_id = student.id

    response = client.post(f"/api/admin/companies/{company_id}/approval", json={"action": "approve"})
    assert response.status_code == 200

    client.post("/api/auth/logout")

    response = login(client, "company", "hr@northstar.test.local", "company123")
    assert response.status_code == 200

    approved_drive_response = client.post(
        "/api/company/drives",
        json={
            "title": "Data Analyst",
            "job_description": "Work on dashboards and hiring analytics.",
            "eligibility_criteria": "BS students from data programs",
            "skills_required": "Python, SQL, Dashboards",
            "experience_required": "0-1 years",
            "salary_package": "9 LPA",
            "benefits": "Remote allowance",
            "location": "Remote",
            "application_deadline": "2026-04-22",
        },
    )
    assert approved_drive_response.status_code == 201

    pending_drive_response = client.post(
        "/api/company/drives",
        json={
            "title": "Operations Analyst",
            "job_description": "Support operations reporting.",
            "application_deadline": "2026-05-01",
        },
    )
    assert pending_drive_response.status_code == 201

    with app.app_context():
        approved_drive = PlacementDrive.query.filter_by(company_id=company_id, title="Data Analyst").first()
        pending_drive = PlacementDrive.query.filter_by(company_id=company_id, title="Operations Analyst").first()
        assert approved_drive is not None
        assert pending_drive is not None
        approved_drive_id = approved_drive.id

    client.post("/api/auth/logout")
    login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])

    response = client.post(f"/api/admin/drives/{approved_drive_id}/status", json={"action": "approve"})
    assert response.status_code == 200

    client.post("/api/auth/logout")

    response = login(client, "student", "ravi.student@test.local", "student123")
    assert response.status_code == 200

    response = client.get(
        "/api/student/dashboard",
        query_string={
            "company_q": "Northstar",
            "title_q": "Data",
            "skill_q": "SQL",
        },
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["summary"] == {
        "available_drive_count": 1,
        "application_count": 0,
        "offer_count": 0,
    }
    assert payload["filters"] == {
        "company_q": "Northstar",
        "title_q": "Data",
        "skill_q": "SQL",
    }
    assert len(payload["available_drives"]) == 1
    assert payload["available_drives"][0]["title"] == "Data Analyst"
    assert payload["available_drives"][0]["has_applied"] is False

    response = client.post(
        "/api/student/profile",
        json={
            "full_name": "Ravi K Student",
            "phone": "9999944444",
            "department": "Programming",
            "program": "BS",
            "graduation_year": "2027",
            "cgpa": "8.90",
            "skills": "Python, SQL, Flask",
            "resume_filename": "ravi_student_resume.pdf",
            "experience_summary": "Updated resume and course project experience.",
        },
    )
    assert response.status_code == 200
    assert response.get_json()["user"]["student_profile"]["resume_filename"] == "ravi_student_resume.pdf"

    response = client.post("/api/student/applications", json={"drive_id": approved_drive_id})
    assert response.status_code == 201
    application_id = response.get_json()["application"]["id"]

    response = client.post("/api/student/applications", json={"drive_id": approved_drive_id})
    assert response.status_code == 409
    assert "already applied" in response.get_json()["error"]

    response = client.get(f"/api/student/applications/{application_id}/offer-letter")
    assert response.status_code == 409

    client.post("/api/auth/logout")
    response = login(client, "company", "hr@northstar.test.local", "company123")
    assert response.status_code == 200

    response = client.post(
        f"/api/company/applications/{application_id}/status",
        json={"action": "shortlist", "feedback": "Good analytics background."},
    )
    assert response.status_code == 200

    response = client.post(
        f"/api/company/applications/{application_id}/interview-schedule",
        json={
            "scheduled_for": "2026-04-28T11:15",
            "mode": "Online",
            "meeting_link": "https://meet.example/northstar",
            "interviewer_name": "Karan Lead",
            "notes": "Analytics and SQL round.",
        },
    )
    assert response.status_code == 200

    response = client.post(
        f"/api/company/applications/{application_id}/status",
        json={"action": "selected", "feedback": "Offer approved."},
    )
    assert response.status_code == 200

    client.post("/api/auth/logout")
    response = login(client, "student", "ravi.student@test.local", "student123")
    assert response.status_code == 200

    response = client.get("/api/student/dashboard")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["summary"] == {
        "available_drive_count": 1,
        "application_count": 1,
        "offer_count": 1,
    }
    assert payload["available_drives"][0]["has_applied"] is True
    assert len(payload["applications"]) == 1

    application = payload["applications"][0]
    assert application["status"] == "offer"
    assert application["feedback"] == "Offer approved."
    assert application["interview_schedule"]["interviewer_name"] == "Karan Lead"
    assert application["can_download_offer_letter"] is True

    response = client.get(f"/api/student/applications/{application_id}/offer-letter")
    assert response.status_code == 200
    assert "attachment" in response.headers["Content-Disposition"]
    body = response.get_data(as_text=True)
    assert "Northstar Analytics" in body
    assert "Data Analyst" in body
    assert "Ravi K Student" in body

    with app.app_context():
        student = db.session.get(User, student_id)
        application = db.session.get(Application, application_id)
        approved_drive = db.session.get(PlacementDrive, approved_drive_id)
        pending_drive = PlacementDrive.query.filter_by(company_id=company_id, title="Operations Analyst").first()

        assert student is not None
        assert student.full_name == "Ravi K Student"
        assert student.student_profile.resume_filename == "ravi_student_resume.pdf"
        assert application is not None
        assert application.status == ApplicationStatus.OFFER
        assert application.interview_schedule is not None
        assert approved_drive is not None
        assert approved_drive.status == DriveStatus.APPROVED
        assert pending_drive is not None
        assert pending_drive.status == DriveStatus.PENDING
