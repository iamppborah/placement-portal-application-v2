from __future__ import annotations

from datetime import date, timedelta
from time import time_ns

from playwright.sync_api import expect


def unique_suffix() -> str:
    return str(time_ns())[-6:]


def wait_for_app(page) -> None:
    page.wait_for_function("() => !!document.querySelector('#app')?.__vue_app__")
    expect(page.get_by_role("heading", name="Placement Portal Application V2")).to_be_visible()


def goto_view(page, view: str = "login") -> None:
    page.goto(f"/#{view}", wait_until="domcontentloaded")
    wait_for_app(page)


def fill_input(container, label: str, value: str) -> None:
    container.locator(f"label:text-is('{label}') + input").fill(value)


def fill_textarea(container, label: str, value: str) -> None:
    container.locator(f"label:text-is('{label}') + textarea").fill(value)


def login(page, role: str, email: str, password: str) -> None:
    goto_view(page, "login")
    page.locator("label:text-is('Role') + select").select_option(role)
    page.locator("label:text-is('Email') + input").fill(email)
    page.locator("label:text-is('Password') + input").fill(password)
    page.get_by_role("button", name="Login").click()


def logout(page) -> None:
    page.get_by_role("button", name="Logout").click()
    expect(page.get_by_role("heading", name="Login")).to_be_visible()


def test_browser_student_and_company_registration_flow(page):
    suffix = unique_suffix()
    student_email = f"student{suffix}@test.local"
    company_email = f"hr{suffix}@test.local"

    goto_view(page, "login")

    page.get_by_role("button", name="Student Registration").click()
    expect(page.get_by_role("heading", name="Student Registration")).to_be_visible()
    student_card = page.locator(".card-body").filter(has=page.get_by_role("heading", name="Student Registration"))
    fill_input(student_card, "Full Name", f"UI Student {suffix}")
    fill_input(student_card, "Student ID", f"STU{suffix}")
    fill_input(student_card, "Email", student_email)
    fill_input(student_card, "Phone", "9999988888")
    fill_input(student_card, "Department", "CSE")
    fill_input(student_card, "Program", "BS")
    fill_input(student_card, "Graduation Year", "2026")
    fill_input(student_card, "CGPA", "8.92")
    fill_input(student_card, "Skills", "Flask, Vue, Redis")
    fill_textarea(student_card, "Experience Summary", "Built dashboards and automation flows.")
    fill_input(student_card, "Password", "student123")
    page.get_by_role("button", name="Create Student Account").click()

    expect(page.get_by_role("heading", name="Login")).to_be_visible()
    expect(page.locator("label:text-is('Email') + input")).to_have_value(student_email)

    login(page, "student", student_email, "student123")
    expect(page.get_by_role("heading", name="Student Dashboard")).to_be_visible()
    expect(page.get_by_text(f"UI Student {suffix}")).to_be_visible()

    fill_input(page, "Resume Reference", f"resume-{suffix}.pdf")
    page.get_by_role("button", name="Update Profile").click()
    expect(page.locator(".alert")).to_contain_text("Student profile updated successfully.")

    logout(page)

    page.get_by_role("button", name="Company Registration").click()
    expect(page.get_by_role("heading", name="Company Registration")).to_be_visible()
    company_card = page.locator(".card-body").filter(has=page.get_by_role("heading", name="Company Registration"))
    fill_input(company_card, "Company Name", f"Orbit UI {suffix}")
    fill_input(company_card, "Email", company_email)
    fill_input(company_card, "Phone", "9888877777")
    fill_input(company_card, "Industry", "Software")
    fill_input(company_card, "Location", "Bengaluru")
    fill_input(company_card, "Website", "https://orbit-ui.example")
    fill_input(company_card, "HR Contact Name", "Riya Hiring")
    fill_input(company_card, "HR Contact Email", f"riya{suffix}@orbit-ui.example")
    fill_input(company_card, "HR Contact Phone", "9888877777")
    fill_textarea(company_card, "About Company", "Hiring platform and product engineers.")
    fill_input(company_card, "Password", "company123")
    page.get_by_role("button", name="Create Company Account").click()

    expect(page.get_by_role("heading", name="Company Approval Pending")).to_be_visible()

    login(page, "company", company_email, "company123")
    expect(page.get_by_role("heading", name="Company Approval Pending")).to_be_visible()


def test_browser_end_to_end_placement_workflow_and_jobs(app, page):
    suffix = unique_suffix()
    student_name = f"Browser Student {suffix}"
    student_email = f"browser.student{suffix}@test.local"
    student_id = f"BSTU{suffix}"
    company_name = f"Browser Labs {suffix}"
    company_email = f"hr.browser{suffix}@test.local"
    drive_title = f"Platform Engineer {suffix}"
    drive_deadline = (date.today() + timedelta(days=10)).isoformat()
    joining_date = (date.today() + timedelta(days=30)).isoformat()

    goto_view(page, "login")

    page.get_by_role("button", name="Student Registration").click()
    student_card = page.locator(".card-body").filter(has=page.get_by_role("heading", name="Student Registration"))
    fill_input(student_card, "Full Name", student_name)
    fill_input(student_card, "Student ID", student_id)
    fill_input(student_card, "Email", student_email)
    fill_input(student_card, "Phone", "9000000001")
    fill_input(student_card, "Department", "CSE")
    fill_input(student_card, "Program", "BS")
    fill_input(student_card, "Graduation Year", "2026")
    fill_input(student_card, "CGPA", "8.75")
    fill_input(student_card, "Skills", "Flask, Vue, SQL")
    fill_textarea(student_card, "Experience Summary", "Built internal apps and automation tools.")
    fill_input(student_card, "Password", "student123")
    page.get_by_role("button", name="Create Student Account").click()
    expect(page.get_by_role("heading", name="Login")).to_be_visible()

    page.get_by_role("button", name="Company Registration").click()
    company_card = page.locator(".card-body").filter(has=page.get_by_role("heading", name="Company Registration"))
    fill_input(company_card, "Company Name", company_name)
    fill_input(company_card, "Email", company_email)
    fill_input(company_card, "Phone", "9000000002")
    fill_input(company_card, "Industry", "Product")
    fill_input(company_card, "Location", "Chennai")
    fill_input(company_card, "Website", "https://browser-labs.example")
    fill_input(company_card, "HR Contact Name", "Hiring Lead")
    fill_input(company_card, "HR Contact Email", f"hiring{suffix}@browser-labs.example")
    fill_input(company_card, "HR Contact Phone", "9000000002")
    fill_textarea(company_card, "About Company", "Hiring full-stack engineers.")
    fill_input(company_card, "Password", "company123")
    page.get_by_role("button", name="Create Company Account").click()
    expect(page.get_by_role("heading", name="Company Approval Pending")).to_be_visible()

    login(page, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    expect(page.get_by_role("heading", name="Admin Dashboard")).to_be_visible()

    company_pending_card = page.locator(".list-group-item").filter(has=page.get_by_text(company_name))
    expect(company_pending_card).to_be_visible()
    company_pending_card.get_by_role("button", name="Approve").click()
    expect(page.locator(".alert")).to_contain_text("Company approved successfully.")

    logout(page)

    login(page, "company", company_email, "company123")
    expect(page.get_by_role("heading", name="Company Dashboard")).to_be_visible()
    expect(page.get_by_text(company_name)).to_be_visible()

    fill_input(page, "Role Title", drive_title)
    fill_input(page, "Application Deadline", drive_deadline)
    fill_input(page, "Skills Required", "Flask, Vue, Redis")
    fill_input(page, "Experience Required", "0-2 years")
    fill_input(page, "Salary Package", "12 LPA")
    fill_input(page, "Benefits", "Medical and wellness")
    fill_input(page, "Location", "Remote")
    fill_input(page, "Eligibility Criteria", "Strong backend and frontend basics")
    fill_textarea(page, "Job Description", "Build internal systems and placement workflows.")
    page.get_by_role("button", name="Create Job Posting").click()
    expect(page.locator(".alert")).to_contain_text("Placement drive created and sent for admin approval.")
    drive_row = page.locator("tr").filter(has=page.get_by_text(drive_title))
    expect(drive_row).to_be_visible()
    expect(drive_row).to_contain_text("pending")

    logout(page)

    login(page, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    drive_admin_row = page.locator("tr").filter(has=page.get_by_text(drive_title))
    expect(drive_admin_row).to_be_visible()
    drive_admin_row.get_by_role("button", name="Approve").click()
    expect(page.locator(".alert")).to_contain_text("Placement drive updated successfully.")

    page.get_by_role("button", name="Run Monthly Report Job").click()
    expect(page.locator(".alert")).to_contain_text("Monthly report job triggered.")
    expect(page.get_by_role("link", name="Download").first).to_be_visible()

    logout(page)

    login(page, "student", student_email, "student123")
    expect(page.get_by_role("heading", name="Student Dashboard")).to_be_visible()
    student_drive_row = page.locator("tr").filter(has=page.get_by_text(drive_title))
    expect(student_drive_row).to_be_visible()
    student_drive_row.get_by_role("button", name="Apply").click()
    expect(page.locator(".alert")).to_contain_text("Application submitted successfully.")
    expect(student_drive_row.get_by_role("button", name="Applied")).to_be_disabled()

    page.get_by_role("button", name="Export Application History").click()
    expect(page.locator(".alert")).to_contain_text("Application export job triggered.")
    exports_section = page.get_by_role("heading", name="Exports").locator("..")
    expect(exports_section.get_by_role("link", name="Download").first).to_be_visible()

    logout(page)

    login(page, "company", company_email, "company123")
    applicant_row = page.locator("tr").filter(has=page.get_by_text(student_name))
    expect(applicant_row).to_be_visible()
    applicant_row.locator("textarea").fill("Strong platform fit.")
    applicant_row.get_by_role("button", name="Shortlist").click()
    expect(page.locator(".alert")).to_contain_text("Application status updated successfully.")

    applicant_row = page.locator("tr").filter(has=page.get_by_text(student_name))
    applicant_row.locator("input[type='datetime-local']").fill(f"{date.today().isoformat()}T10:30")
    applicant_row.locator("input[placeholder='Mode']").fill("Online")
    applicant_row.locator("input[placeholder='Interviewer']").fill("Priya Manager")
    applicant_row.locator("input[placeholder='Meeting link']").fill("https://meet.example/browser-labs")
    applicant_row.get_by_role("button", name="Schedule Interview").click()
    expect(page.locator(".alert")).to_contain_text("Interview schedule saved successfully.")

    applicant_row = page.locator("tr").filter(has=page.get_by_text(student_name))
    applicant_row.get_by_role("button", name="Selected").click()
    expect(page.locator(".alert")).to_contain_text("Application status updated successfully.")

    applicant_row = page.locator("tr").filter(has=page.get_by_text(student_name))
    applicant_row.locator("input[type='date']").first.fill(joining_date)
    applicant_row.get_by_role("button", name="Mark Placed").click()
    expect(page.locator(".alert")).to_contain_text("Application status updated successfully.")
    expect(page.get_by_role("heading", name="Placement History")).to_be_visible()
    expect(page.get_by_text(student_name)).to_be_visible()

    page.get_by_role("button", name="Export Company History").click()
    expect(page.locator(".alert")).to_contain_text("Company history export job triggered.")
    expect(page.get_by_role("link", name="Download").first).to_be_visible()

    logout(page)

    login(page, "admin", app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])
    expect(page.get_by_role("heading", name="Placement History")).to_be_visible()
    expect(page.get_by_text(student_name).first).to_be_visible()
    expect(page.get_by_text(company_name).first).to_be_visible()
