from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request

from backend.models import AccountStatus, ApprovalStatus, StudentProfile, User, UserRole
from backend.services.auth import current_user, login_user, logout_user
from backend.services.cache import invalidate_admin_company_search_cache, invalidate_admin_student_search_cache
from backend.services.serializers import serialize_user
from backend.extensions import db


auth_api = Blueprint("auth_api", __name__, url_prefix="/api/auth")


@auth_api.get("/me")
def me():
    user = current_user()
    if user is None:
        return jsonify({"authenticated": False, "user": None}), 200

    return jsonify({"authenticated": True, "user": serialize_user(user)}), 200


@auth_api.post("/login")
def login():
    payload = request.get_json(silent=True) or {}
    role = payload.get("role")
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    if not role or not email or not password:
        return jsonify({"error": "Role, email, and password are required."}), 400

    try:
        role_enum = UserRole(role)
    except ValueError:
        return jsonify({"error": "Invalid role supplied."}), 400

    user = User.query.filter_by(email=email, role=role_enum).first()
    if user is None or not user.check_password(password):
        return jsonify({"error": "Invalid credentials."}), 401

    if user.account_status != AccountStatus.ACTIVE:
        return (
            jsonify(
                {
                    "error": "This account is not active.",
                    "code": f"account_{user.account_status.value}",
                }
            ),
            403,
        )

    if user.role == UserRole.COMPANY and user.approval_status != ApprovalStatus.APPROVED:
        return (
            jsonify(
                {
                    "error": f"Company account is {user.approval_status.value}.",
                    "code": f"company_{user.approval_status.value}",
                    "approval_status": user.approval_status.value,
                }
            ),
            403,
        )

    login_user(user)
    return jsonify({"user": serialize_user(user)}), 200


@auth_api.post("/logout")
def logout():
    logout_user()
    return jsonify({"message": "Logged out successfully."}), 200


@auth_api.post("/register/student")
def register_student():
    payload = request.get_json(silent=True) or {}

    required_fields = [
        "full_name",
        "email",
        "password",
        "student_identifier",
    ]
    missing = [field for field in required_fields if not (payload.get(field) or "").strip()]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

    email = payload["email"].strip().lower()
    student_identifier = payload["student_identifier"].strip().upper()

    if User.query.filter_by(email=email).first() is not None:
        return jsonify({"error": "Email is already registered."}), 409

    if StudentProfile.query.filter_by(student_identifier=student_identifier).first() is not None:
        return jsonify({"error": "Student ID is already registered."}), 409

    try:
        graduation_year = parse_optional_int(payload.get("graduation_year"), "Graduation year")
        cgpa = parse_optional_decimal(payload.get("cgpa"), "CGPA")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    student = User(
        full_name=payload["full_name"].strip(),
        email=email,
        phone=(payload.get("phone") or "").strip() or None,
        role=UserRole.STUDENT,
        approval_status=ApprovalStatus.APPROVED,
    )
    student.set_password(payload["password"])
    student.student_profile = StudentProfile(
        student_identifier=student_identifier,
        department=(payload.get("department") or "").strip() or None,
        program=(payload.get("program") or "").strip() or None,
        graduation_year=graduation_year,
        cgpa=cgpa,
        skills=(payload.get("skills") or "").strip() or None,
        experience_summary=(payload.get("experience_summary") or "").strip() or None,
    )

    db.session.add(student)
    db.session.commit()
    invalidate_admin_student_search_cache()

    return jsonify({"message": "Student registration completed successfully."}), 201


@auth_api.post("/register/company")
def register_company():
    payload = request.get_json(silent=True) or {}

    required_fields = [
        "company_name",
        "email",
        "password",
    ]
    missing = [field for field in required_fields if not (payload.get(field) or "").strip()]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

    email = payload["email"].strip().lower()
    company_name = payload["company_name"].strip()

    if User.query.filter_by(email=email).first() is not None:
        return jsonify({"error": "Email is already registered."}), 409

    from backend.models import CompanyProfile

    if CompanyProfile.query.filter_by(company_name=company_name).first() is not None:
        return jsonify({"error": "Company name is already registered."}), 409

    company = User(
        full_name=company_name,
        email=email,
        phone=(payload.get("phone") or "").strip() or None,
        role=UserRole.COMPANY,
        approval_status=ApprovalStatus.PENDING,
    )
    company.set_password(payload["password"])
    company.company_profile = CompanyProfile(
        company_name=company_name,
        industry=(payload.get("industry") or "").strip() or None,
        location=(payload.get("location") or "").strip() or None,
        website=(payload.get("website") or "").strip() or None,
        hr_contact_name=(payload.get("hr_contact_name") or "").strip() or None,
        hr_contact_email=(payload.get("hr_contact_email") or "").strip() or None,
        hr_contact_phone=(payload.get("hr_contact_phone") or "").strip() or None,
        about_company=(payload.get("about_company") or "").strip() or None,
    )

    db.session.add(company)
    db.session.commit()
    invalidate_admin_company_search_cache()

    return jsonify({"message": "Company registration submitted for admin approval."}), 201


def parse_optional_int(value, field_label):
    text = str(value).strip() if value is not None else ""
    if not text:
        return None
    try:
        return int(text)
    except ValueError as exc:
        raise ValueError(f"{field_label} must be a valid integer.") from exc


def parse_optional_decimal(value, field_label):
    text = str(value).strip() if value is not None else ""
    if not text:
        return None
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"{field_label} must be a valid number.") from exc
