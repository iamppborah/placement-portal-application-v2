from datetime import date

from backend.extensions import db
from backend.models import AccountStatus, Application, ApplicationStatus, ApprovalStatus, DriveStatus, PlacementDrive, User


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
        "full_name": "Kiran Student",
        "student_identifier": "STU4100",
        "email": "kiran.student@test.local",
        "phone": "9000012345",
        "department": "CSE",
        "program": "BS",
        "graduation_year": "2026",
        "cgpa": "8.40",
        "skills": "Vue, APIs",
        "experience_summary": "Worked on course projects.",
        "password": "student123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/student", json=payload)


def register_company(client, **overrides):
    payload = {
        "company_name": "Nebula Systems",
        "email": "hr@nebula.test.local",
        "phone": "9888811111",
        "industry": "Fintech",
        "location": "Bengaluru",
        "website": "https://nebula.example",
        "hr_contact_name": "Mira HR",
        "hr_contact_email": "mira.hr@nebula.example",
        "hr_contact_phone": "9888811111",
        "about_company": "Hiring platform and product engineers.",
        "password": "company123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/company", json=payload)


def test_root_includes_admin_management_sections(client):
    response = client.get("/")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Search Students" in body
    assert "Search Companies" in body
    assert "Placement Drives" in body
    assert "Applications" in body


def test_admin_can_search_and_manage_students_companies_drives_and_applications(app, client):
    assert register_student(client).status_code == 201
    assert register_company(client).status_code == 201
    assert (
        register_company(
            client,
            company_name="RemoveCo Logistics",
            email="hr@removeco.test.local",
            industry="Logistics",
        ).status_code
        == 201
    )

    response = login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    assert response.status_code == 200

    with app.app_context():
        approved_company = User.query.filter_by(email="hr@nebula.test.local").first()
        removable_company = User.query.filter_by(email="hr@removeco.test.local").first()
        student = User.query.filter_by(email="kiran.student@test.local").first()

        assert approved_company is not None
        assert removable_company is not None
        assert student is not None

        approved_company_id = approved_company.id
        removable_company_id = removable_company.id
        student_id = student.id

    response = client.post(
        f"/api/admin/companies/{approved_company_id}/approval",
        json={"action": "approve"},
    )
    assert response.status_code == 200
    assert response.get_json()["company"]["approval_status"] == "approved"

    with app.app_context():
        drive = PlacementDrive(
            company_id=approved_company_id,
            title="Backend Engineer",
            job_description="Build APIs and admin tooling.",
            eligibility_criteria="BS students with API experience",
            skills_required="Flask, Vue, SQL",
            experience_required="0-2 years",
            salary_package="12 LPA",
            benefits="Health insurance",
            location="Remote",
            application_deadline=date(2026, 4, 15),
            status=DriveStatus.PENDING,
        )
        db.session.add(drive)
        db.session.commit()

        application = Application(
            student_id=student_id,
            drive_id=drive.id,
            status=ApplicationStatus.APPLIED,
            feedback="Awaiting initial review.",
        )
        db.session.add(application)
        db.session.commit()

        drive_id = drive.id
        application_id = application.id

    response = client.get(
        "/api/admin/dashboard",
        query_string={
            "student_q": "9000012345",
            "company_q": "Fintech",
        },
    )
    assert response.status_code == 200

    payload = response.get_json()
    assert payload["counts"] == {
        "students": 1,
        "companies": 2,
        "applications": 1,
        "placement_drives": 1,
    }
    assert payload["filters"] == {
        "student_q": "9000012345",
        "company_q": "Fintech",
    }
    assert len(payload["students"]) == 1
    assert payload["students"][0]["student_profile"]["student_identifier"] == "STU4100"
    assert len(payload["companies"]) == 1
    assert payload["companies"][0]["company_profile"]["company_name"] == "Nebula Systems"
    assert len(payload["pending_companies"]) == 1
    assert payload["pending_companies"][0]["company_profile"]["company_name"] == "RemoveCo Logistics"
    assert len(payload["drives"]) == 1
    assert payload["drives"][0]["status"] == "pending"
    assert len(payload["applications"]) == 1
    assert payload["applications"][0]["student_phone"] == "9000012345"

    response = client.post(
        f"/api/admin/users/{student_id}/account-status",
        json={"action": "deactivate"},
    )
    assert response.status_code == 200
    assert response.get_json()["user"]["account_status"] == "inactive"

    response = client.post(
        f"/api/admin/users/{approved_company_id}/account-status",
        json={"action": "blacklist"},
    )
    assert response.status_code == 200
    assert response.get_json()["user"]["account_status"] == "blacklisted"

    response = client.post(
        f"/api/admin/drives/{drive_id}/status",
        json={"action": "approve"},
    )
    assert response.status_code == 200
    assert response.get_json()["drive"]["status"] == "approved"

    response = client.delete(f"/api/admin/drives/{drive_id}")
    assert response.status_code == 409
    assert "applications exist" in response.get_json()["error"]

    response = client.delete(f"/api/admin/applications/{application_id}")
    assert response.status_code == 200

    response = client.delete(f"/api/admin/drives/{drive_id}")
    assert response.status_code == 200

    response = client.delete(f"/api/admin/companies/{removable_company_id}")
    assert response.status_code == 200

    response = client.delete(f"/api/admin/students/{student_id}")
    assert response.status_code == 200

    with app.app_context():
        approved_company = User.query.filter_by(id=approved_company_id).first()
        removable_company = User.query.filter_by(id=removable_company_id).first()
        student = User.query.filter_by(id=student_id).first()

        assert approved_company is not None
        assert approved_company.approval_status == ApprovalStatus.APPROVED
        assert approved_company.account_status == AccountStatus.BLACKLISTED
        assert removable_company is None
        assert student is None
