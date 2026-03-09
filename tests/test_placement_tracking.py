from backend.extensions import db
from backend.models import Application, ApplicationStatus, Placement, PlacementDrive, PlacementStatus, User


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
        "full_name": "Maya Student",
        "student_identifier": "STU7100",
        "email": "maya.student@test.local",
        "phone": "9999955555",
        "department": "Data Science",
        "program": "BS",
        "graduation_year": "2026",
        "cgpa": "8.55",
        "skills": "Python, SQL, APIs",
        "experience_summary": "Built end-to-end data apps.",
        "password": "student123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/student", json=payload)


def register_company(client, **overrides):
    payload = {
        "company_name": "Aurora Data",
        "email": "hr@aurora.test.local",
        "phone": "9666600000",
        "industry": "Data",
        "location": "Bengaluru",
        "website": "https://aurora.example",
        "hr_contact_name": "Neha HR",
        "hr_contact_email": "neha.hr@aurora.example",
        "hr_contact_phone": "9666600000",
        "about_company": "Hiring data and backend engineers.",
        "password": "company123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/company", json=payload)


def test_root_contains_placement_tracking_sections(client):
    response = client.get("/")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Placement History" in body
    assert "Mark Placed" in body


def test_application_and_placement_history_are_tracked_across_all_dashboards(app, client):
    assert register_student(client).status_code == 201
    assert register_company(client).status_code == 201

    response = login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    assert response.status_code == 200

    with app.app_context():
        company = User.query.filter_by(email="hr@aurora.test.local").first()
        student = User.query.filter_by(email="maya.student@test.local").first()

        assert company is not None
        assert student is not None

        company_id = company.id
        student_id = student.id

    response = client.post(f"/api/admin/companies/{company_id}/approval", json={"action": "approve"})
    assert response.status_code == 200

    client.post("/api/auth/logout")
    response = login(client, "company", "hr@aurora.test.local", "company123")
    assert response.status_code == 200

    response = client.post(
        "/api/company/drives",
        json={
            "title": "Platform Engineer",
            "job_description": "Build internal data platform services.",
            "skills_required": "Python, SQL, Flask",
            "salary_package": "13 LPA",
            "location": "Remote",
            "application_deadline": "2026-04-29",
        },
    )
    assert response.status_code == 201

    with app.app_context():
        drive = PlacementDrive.query.filter_by(company_id=company_id, title="Platform Engineer").first()
        assert drive is not None
        drive_id = drive.id

    client.post("/api/auth/logout")
    login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])

    response = client.post(f"/api/admin/drives/{drive_id}/status", json={"action": "approve"})
    assert response.status_code == 200
    assert response.get_json()["drive"]["status"] == "approved"

    client.post("/api/auth/logout")
    response = login(client, "student", "maya.student@test.local", "student123")
    assert response.status_code == 200

    response = client.get("/api/student/dashboard")
    assert response.status_code == 200
    payload = response.get_json()
    assert len(payload["available_drives"]) == 1
    assert payload["available_drives"][0]["id"] == drive_id
    assert payload["available_drives"][0]["has_applied"] is False

    response = client.post("/api/student/applications", json={"drive_id": drive_id})
    assert response.status_code == 201
    application_id = response.get_json()["application"]["id"]

    response = client.post("/api/student/applications", json={"drive_id": drive_id})
    assert response.status_code == 409

    client.post("/api/auth/logout")
    response = login(client, "company", "hr@aurora.test.local", "company123")
    assert response.status_code == 200

    response = client.post(
        f"/api/company/applications/{application_id}/status",
        json={"action": "shortlist", "feedback": "Good fit for the role."},
    )
    assert response.status_code == 200
    assert response.get_json()["application"]["status"] == "shortlisted"

    response = client.post(
        f"/api/company/applications/{application_id}/interview-schedule",
        json={
            "scheduled_for": "2026-05-03T09:30",
            "mode": "Online",
            "meeting_link": "https://meet.example/aurora",
            "interviewer_name": "Sanjay Lead",
            "notes": "Architecture round.",
        },
    )
    assert response.status_code == 200
    assert response.get_json()["application"]["status"] == "interview"

    response = client.post(
        f"/api/company/applications/{application_id}/status",
        json={"action": "selected", "feedback": "Offer approved by hiring committee."},
    )
    assert response.status_code == 200
    assert response.get_json()["application"]["status"] == "offer"

    response = client.post(
        f"/api/company/applications/{application_id}/status",
        json={
            "action": "placed",
            "feedback": "Candidate accepted the offer.",
            "joining_date": "2026-07-01",
        },
    )
    assert response.status_code == 200
    placed_application = response.get_json()["application"]
    assert placed_application["status"] == "placed"
    assert placed_application["placement"]["status"] == "active"
    assert placed_application["placement"]["joining_date"] == "2026-07-01"

    response = client.get("/api/company/dashboard")
    assert response.status_code == 200
    company_payload = response.get_json()
    assert len(company_payload["placements"]) == 1
    assert company_payload["placements"][0]["student_identifier"] == "STU7100"
    assert company_payload["placements"][0]["status"] == "active"
    assert company_payload["applications"][0]["placement"]["status"] == "active"

    client.post("/api/auth/logout")
    response = login(client, "student", "maya.student@test.local", "student123")
    assert response.status_code == 200

    response = client.get("/api/student/dashboard")
    assert response.status_code == 200
    student_payload = response.get_json()
    assert len(student_payload["applications"]) == 1
    assert student_payload["applications"][0]["status"] == "placed"
    assert student_payload["applications"][0]["placement"]["status"] == "active"
    assert len(student_payload["placements"]) == 1
    assert student_payload["placements"][0]["company_name"] == "Aurora Data"

    response = client.get(f"/api/student/applications/{application_id}/offer-letter")
    assert response.status_code == 200
    document_text = response.get_data(as_text=True)
    assert "Placement Confirmation" in document_text
    assert "Aurora Data" in document_text

    client.post("/api/auth/logout")
    response = login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    assert response.status_code == 200

    response = client.get("/api/admin/dashboard")
    assert response.status_code == 200
    admin_payload = response.get_json()
    assert len(admin_payload["placements"]) == 1
    assert admin_payload["placements"][0]["status"] == "active"
    assert admin_payload["applications"][0]["status"] == "placed"
    assert admin_payload["applications"][0]["placement"]["status"] == "active"

    client.post("/api/auth/logout")
    login(client, "company", "hr@aurora.test.local", "company123")

    response = client.post(
        f"/api/company/applications/{application_id}/status",
        json={"action": "reject", "feedback": "Candidate deferred joining."},
    )
    assert response.status_code == 200
    assert response.get_json()["application"]["status"] == "rejected"
    assert response.get_json()["application"]["placement"]["status"] == "withdrawn"

    client.post("/api/auth/logout")
    login(client, "student", "maya.student@test.local", "student123")
    response = client.get("/api/student/dashboard")
    assert response.status_code == 200
    student_payload = response.get_json()
    assert student_payload["applications"][0]["status"] == "rejected"
    assert student_payload["placements"][0]["status"] == "withdrawn"

    client.post("/api/auth/logout")
    login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    response = client.get("/api/admin/dashboard")
    assert response.status_code == 200
    admin_payload = response.get_json()
    assert admin_payload["placements"][0]["status"] == "withdrawn"

    with app.app_context():
        application = db.session.get(Application, application_id)
        placement = Placement.query.filter_by(application_id=application_id).first()

        assert application is not None
        assert application.status == ApplicationStatus.REJECTED
        assert application.student_id == student_id
        assert placement is not None
        assert placement.status == PlacementStatus.WITHDRAWN
        assert placement.joining_date.isoformat() == "2026-07-01"
