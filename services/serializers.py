from models import User, UserRole


def serialize_user(user: User) -> dict:
    payload = {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role.value,
        "approval_status": user.approval_status.value,
        "account_status": user.account_status.value,
    }

    if user.role == UserRole.COMPANY and user.company_profile is not None:
        payload["company_profile"] = {
            "company_name": user.company_profile.company_name,
            "industry": user.company_profile.industry,
            "location": user.company_profile.location,
            "website": user.company_profile.website,
            "hr_contact_name": user.company_profile.hr_contact_name,
            "hr_contact_email": user.company_profile.hr_contact_email,
            "hr_contact_phone": user.company_profile.hr_contact_phone,
        }
    elif user.role == UserRole.STUDENT and user.student_profile is not None:
        payload["student_profile"] = {
            "student_identifier": user.student_profile.student_identifier,
            "department": user.student_profile.department,
            "program": user.student_profile.program,
            "graduation_year": user.student_profile.graduation_year,
            "cgpa": float(user.student_profile.cgpa) if user.student_profile.cgpa is not None else None,
            "skills": user.student_profile.skills,
            "experience_summary": user.student_profile.experience_summary,
        }

    return payload
