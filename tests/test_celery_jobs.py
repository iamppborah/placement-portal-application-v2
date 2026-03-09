from datetime import date, timedelta

from backend.celery_app import celery_app
from backend.project_settings import AppSettings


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
        "full_name": "Sara Student",
        "student_identifier": "STU8100",
        "email": "sara.student@test.local",
        "phone": "9999966666",
        "department": "Programming",
        "program": "BS",
        "graduation_year": "2026",
        "cgpa": "8.60",
        "skills": "Python, SQL, Vue",
        "experience_summary": "Worked on analytics and product projects.",
        "password": "student123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/student", json=payload)


def register_company(client, **overrides):
    payload = {
        "company_name": "Vector Labs",
        "email": "hr@vector.test.local",
        "phone": "9555500000",
        "industry": "AI",
        "location": "Chennai",
        "website": "https://vector.example",
        "hr_contact_name": "Vani HR",
        "hr_contact_email": "vani.hr@vector.example",
        "hr_contact_phone": "9555500000",
        "about_company": "Hiring engineering and analytics talent.",
        "password": "company123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/company", json=payload)


def test_root_contains_background_job_sections(client):
    response = client.get("/")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Background Jobs" in body
    assert "Export Application History" in body
    assert "Export Company History" in body


def test_celery_jobs_generate_notifications_reports_and_exports(app, client):
    first_deadline = (date.today() + timedelta(days=1)).isoformat()
    second_deadline = (date.today() + timedelta(days=2)).isoformat()

    assert register_student(client).status_code == 201
    assert register_company(client).status_code == 201

    response = login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    assert response.status_code == 200

    assert AppSettings.CELERY_BROKER_URL.startswith("redis://")
    assert AppSettings.CELERY_RESULT_BACKEND.startswith("redis://")
    assert celery_app.conf.broker_url == app.config["CELERY_BROKER_URL"]
    assert celery_app.conf.result_backend == app.config["CELERY_RESULT_BACKEND"]
    assert "daily-deadline-reminders" in celery_app.conf.beat_schedule
    assert "monthly-admin-report" in celery_app.conf.beat_schedule

    admin_dashboard = client.get("/api/admin/dashboard").get_json()
    company_id = admin_dashboard["pending_companies"][0]["id"]

    response = client.post(f"/api/admin/companies/{company_id}/approval", json={"action": "approve"})
    assert response.status_code == 200

    client.post("/api/auth/logout")
    response = login(client, "company", "hr@vector.test.local", "company123")
    assert response.status_code == 200

    response = client.post(
        "/api/company/drives",
        json={
                "title": "Data Engineer",
                "job_description": "Build data APIs and internal tools.",
                "skills_required": "Python, SQL, Flask",
                "salary_package": "12 LPA",
                "application_deadline": first_deadline,
            },
        )
    assert response.status_code == 201
    first_drive_id = response.get_json()["drive"]["id"]

    response = client.post(
        "/api/company/drives",
        json={
                "title": "Frontend Engineer",
                "job_description": "Build UI systems and dashboards.",
                "skills_required": "Vue, JavaScript, CSS",
                "salary_package": "11 LPA",
                "application_deadline": second_deadline,
            },
        )
    assert response.status_code == 201
    second_drive_id = response.get_json()["drive"]["id"]

    client.post("/api/auth/logout")
    login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])

    assert client.post(f"/api/admin/drives/{first_drive_id}/status", json={"action": "approve"}).status_code == 200
    assert client.post(f"/api/admin/drives/{second_drive_id}/status", json={"action": "approve"}).status_code == 200

    client.post("/api/auth/logout")
    response = login(client, "student", "sara.student@test.local", "student123")
    assert response.status_code == 200

    response = client.post("/api/student/applications", json={"drive_id": first_drive_id})
    assert response.status_code == 201
    application_id = response.get_json()["application"]["id"]

    response = client.post("/api/student/exports/applications")
    assert response.status_code == 202

    student_dashboard = client.get("/api/student/dashboard").get_json()
    assert len(student_dashboard["exports"]) == 1
    assert any(notification["notification_type"] == "export_ready" for notification in student_dashboard["notifications"])
    student_export_id = student_dashboard["exports"][0]["id"]

    student_export = client.get(f"/api/student/exports/{student_export_id}/download")
    assert student_export.status_code == 200
    assert "Student ID,Company Name,Drive Title,Application Status" in student_export.get_data(as_text=True)

    client.post("/api/auth/logout")
    response = login(client, "company", "hr@vector.test.local", "company123")
    assert response.status_code == 200

    response = client.post(
        f"/api/company/applications/{application_id}/status",
        json={"action": "placed", "feedback": "Selected for the role.", "joining_date": "2026-07-15"},
    )
    assert response.status_code == 200
    assert response.get_json()["application"]["placement"]["status"] == "active"

    response = client.post("/api/company/exports/history")
    assert response.status_code == 202

    company_dashboard = client.get("/api/company/dashboard").get_json()
    assert len(company_dashboard["exports"]) == 1
    assert len(company_dashboard["placements"]) == 1
    assert any(notification["notification_type"] == "export_ready" for notification in company_dashboard["notifications"])
    company_export_id = company_dashboard["exports"][0]["id"]

    company_export = client.get(f"/api/company/exports/{company_export_id}/download")
    assert company_export.status_code == 200
    assert "Company Name,Student ID,Student Name,Drive Title" in company_export.get_data(as_text=True)

    client.post("/api/auth/logout")
    response = login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    assert response.status_code == 200

    response = client.post("/api/admin/jobs/run-daily-reminders")
    assert response.status_code == 202
    response = client.post("/api/admin/jobs/run-monthly-report")
    assert response.status_code == 202

    admin_dashboard = client.get("/api/admin/dashboard").get_json()
    assert len(admin_dashboard["reports"]) == 1
    assert any(notification["notification_type"] == "monthly_report" for notification in admin_dashboard["notifications"])
    report_id = admin_dashboard["reports"][0]["id"]

    report_download = client.get(f"/api/admin/reports/{report_id}/download")
    assert report_download.status_code == 200
    assert "Monthly Placement Activity Report" in report_download.get_data(as_text=True)

    client.post("/api/auth/logout")
    response = login(client, "student", "sara.student@test.local", "student123")
    assert response.status_code == 200

    student_dashboard = client.get("/api/student/dashboard").get_json()
    assert any(notification["notification_type"] == "daily_reminder" for notification in student_dashboard["notifications"])
