from backend.models import ApprovalStatus, User, UserRole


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
        "full_name": "Aman Student",
        "student_identifier": "STU3001",
        "email": "aman.student@test.local",
        "phone": "9876543210",
        "department": "CSE",
        "program": "BTech",
        "graduation_year": "2026",
        "cgpa": "8.65",
        "skills": "Vue, Flask, SQL",
        "experience_summary": "Worked on full-stack coursework projects.",
        "password": "student123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/student", json=payload)


def register_company(client, **overrides):
    payload = {
        "company_name": "Acme Technologies",
        "email": "hr@acme.test.local",
        "phone": "9988776655",
        "industry": "Software",
        "location": "Bengaluru",
        "website": "https://acme.example",
        "hr_contact_name": "Riya HR",
        "hr_contact_email": "riya.hr@acme.example",
        "hr_contact_phone": "9988776655",
        "about_company": "Hiring for backend and platform roles.",
        "password": "company123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/company", json=payload)


def test_root_serves_vue_entry_shell(client):
    response = client.get("/")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Placement Portal Application V2" in body
    assert "Student Registration" in body
    assert "vue.global.prod.js" in body


def test_student_registration_login_and_role_guarding(app, client):
    response = register_student(client)
    assert response.status_code == 201

    response = login(client, "student", "aman.student@test.local", "student123")
    assert response.status_code == 200
    assert response.get_json()["user"]["role"] == "student"

    response = client.get("/api/auth/me")
    assert response.status_code == 200
    assert response.get_json()["authenticated"] is True
    assert response.get_json()["user"]["student_profile"]["student_identifier"] == "STU3001"

    response = client.get("/api/student/dashboard")
    assert response.status_code == 200
    assert response.get_json()["summary"]["application_count"] == 0

    response = client.get("/api/admin/dashboard")
    assert response.status_code == 403


def test_company_approval_flow_requires_admin_before_company_dashboard(app, client):
    response = register_company(client)
    assert response.status_code == 201

    response = login(client, "company", "hr@acme.test.local", "company123")
    assert response.status_code == 403
    assert response.get_json()["code"] == "company_pending"

    response = client.get("/api/auth/me")
    assert response.status_code == 200
    assert response.get_json()["authenticated"] is False

    response = login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    assert response.status_code == 200
    assert response.get_json()["user"]["role"] == "admin"

    response = client.get("/api/admin/dashboard")
    assert response.status_code == 200
    pending_company = response.get_json()["pending_companies"][0]
    company_id = pending_company["id"]
    assert pending_company["company_profile"]["company_name"] == "Acme Technologies"

    response = client.post(
        f"/api/admin/companies/{company_id}/approval",
        json={"action": "approve"},
    )
    assert response.status_code == 200
    assert response.get_json()["company"]["approval_status"] == "approved"

    client.post("/api/auth/logout")

    response = login(client, "company", "hr@acme.test.local", "company123")
    assert response.status_code == 200
    assert response.get_json()["user"]["role"] == "company"

    response = client.get("/api/company/dashboard")
    assert response.status_code == 200
    assert response.get_json()["user"]["company_profile"]["company_name"] == "Acme Technologies"

    response = client.get("/api/student/dashboard")
    assert response.status_code == 403

    with app.app_context():
        company = User.query.filter_by(email="hr@acme.test.local", role=UserRole.COMPANY).first()
        assert company is not None
        assert company.approval_status == ApprovalStatus.APPROVED
