from backend.extensions import cache, db
from backend.models import PlacementDrive, User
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
        "full_name": "Cache Student",
        "student_identifier": "STU9100",
        "email": "cache.student@test.local",
        "phone": "9888801234",
        "department": "Data Science",
        "program": "BS",
        "graduation_year": "2026",
        "cgpa": "8.30",
        "skills": "Python, SQL",
        "experience_summary": "Cache verification profile.",
        "password": "student123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/student", json=payload)


def register_company(client, **overrides):
    payload = {
        "company_name": "CacheWorks",
        "email": "hr@cacheworks.test.local",
        "phone": "9777711111",
        "industry": "Analytics",
        "location": "Remote",
        "website": "https://cacheworks.example",
        "hr_contact_name": "Cache HR",
        "hr_contact_email": "cache.hr@cacheworks.example",
        "hr_contact_phone": "9777711111",
        "about_company": "Testing cached search and listing flows.",
        "password": "company123",
    }
    payload.update(overrides)
    return client.post("/api/auth/register/company", json=payload)


def test_cache_settings_use_redis_for_app_and_memory_for_tests(app):
    assert AppSettings.CACHE_BACKEND == "redis"
    assert AppSettings.CACHE_REDIS_URL.startswith("redis://")
    assert cache.backend_name == "memory"
    assert app.config["CACHE_BACKEND"] == "memory"


def test_admin_search_results_stay_cached_until_an_invalidation_action(app, client):
    assert register_student(client).status_code == 201
    assert register_company(client).status_code == 201

    response = login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    assert response.status_code == 200

    with app.app_context():
        student = User.query.filter_by(email="cache.student@test.local").first()
        company = User.query.filter_by(email="hr@cacheworks.test.local").first()

        assert student is not None
        assert company is not None

        student_id = student.id
        company_id = company.id

    response = client.get(
        "/api/admin/dashboard",
        query_string={
            "student_q": "Cache Student",
            "company_q": "Analytics",
        },
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert len(payload["students"]) == 1
    assert payload["students"][0]["full_name"] == "Cache Student"
    assert len(payload["companies"]) == 1
    assert payload["companies"][0]["company_profile"]["industry"] == "Analytics"

    with app.app_context():
        student = db.session.get(User, student_id)
        company = db.session.get(User, company_id)
        assert student is not None
        assert company is not None
        assert company.company_profile is not None

        student.full_name = "Updated Student"
        company.company_profile.industry = "Robotics"
        db.session.commit()

    response = client.get(
        "/api/admin/dashboard",
        query_string={
            "student_q": "Cache Student",
            "company_q": "Analytics",
        },
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert len(payload["students"]) == 1
    assert payload["students"][0]["full_name"] == "Cache Student"
    assert len(payload["companies"]) == 1
    assert payload["companies"][0]["company_profile"]["industry"] == "Analytics"

    assert client.post(f"/api/admin/users/{student_id}/account-status", json={"action": "deactivate"}).status_code == 200
    assert client.post(f"/api/admin/users/{company_id}/account-status", json={"action": "blacklist"}).status_code == 200

    response = client.get(
        "/api/admin/dashboard",
        query_string={
            "student_q": "Cache Student",
            "company_q": "Analytics",
        },
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["students"] == []
    assert payload["companies"] == []


def test_student_job_listings_cache_refreshes_after_drive_invalidation(app, client):
    assert register_student(client).status_code == 201
    assert register_company(client, company_name="ListingCache Labs", email="hr@listingcache.test.local").status_code == 201

    response = login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    assert response.status_code == 200

    with app.app_context():
        company = User.query.filter_by(email="hr@listingcache.test.local").first()
        assert company is not None
        company_id = company.id

    assert client.post(f"/api/admin/companies/{company_id}/approval", json={"action": "approve"}).status_code == 200

    client.post("/api/auth/logout")
    assert login(client, "company", "hr@listingcache.test.local", "company123").status_code == 200

    response = client.post(
        "/api/company/drives",
        json={
            "title": "Data Engineer",
            "job_description": "Build pipelines and platform APIs.",
            "skills_required": "Python, SQL",
            "salary_package": "12 LPA",
            "application_deadline": "2026-04-25",
        },
    )
    assert response.status_code == 201

    with app.app_context():
        drive = PlacementDrive.query.filter_by(company_id=company_id, title="Data Engineer").first()
        assert drive is not None
        drive_id = drive.id

    client.post("/api/auth/logout")
    assert login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"]).status_code == 200
    assert client.post(f"/api/admin/drives/{drive_id}/status", json={"action": "approve"}).status_code == 200

    client.post("/api/auth/logout")
    assert login(client, "student", "cache.student@test.local", "student123").status_code == 200

    response = client.get("/api/student/dashboard", query_string={"title_q": "Data"})
    assert response.status_code == 200
    payload = response.get_json()
    assert len(payload["available_drives"]) == 1
    assert payload["available_drives"][0]["title"] == "Data Engineer"

    with app.app_context():
        drive = db.session.get(PlacementDrive, drive_id)
        assert drive is not None
        drive.title = "Platform Engineer"
        db.session.commit()

    response = client.get("/api/student/dashboard", query_string={"title_q": "Data"})
    assert response.status_code == 200
    payload = response.get_json()
    assert len(payload["available_drives"]) == 1
    assert payload["available_drives"][0]["title"] == "Data Engineer"

    client.post("/api/auth/logout")
    assert login(client, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"]).status_code == 200
    assert client.post(f"/api/admin/drives/{drive_id}/status", json={"action": "approve"}).status_code == 200

    client.post("/api/auth/logout")
    assert login(client, "student", "cache.student@test.local", "student123").status_code == 200

    response = client.get("/api/student/dashboard", query_string={"title_q": "Data"})
    assert response.status_code == 200
    assert response.get_json()["available_drives"] == []

    response = client.get("/api/student/dashboard", query_string={"title_q": "Platform"})
    assert response.status_code == 200
    payload = response.get_json()
    assert len(payload["available_drives"]) == 1
    assert payload["available_drives"][0]["title"] == "Platform Engineer"
