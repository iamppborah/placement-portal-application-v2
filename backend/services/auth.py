from functools import wraps

from flask import g, jsonify, session

from backend.extensions import db
from backend.models import AccountStatus, ApprovalStatus, User, UserRole


SESSION_USER_ID_KEY = "auth_user_id"


def load_current_user() -> None:
    user_id = session.get(SESSION_USER_ID_KEY)
    if user_id is None:
        g.current_user = None
        return

    g.current_user = db.session.get(User, user_id)


def current_user():
    return getattr(g, "current_user", None)


def login_user(user: User) -> None:
    session.clear()
    session[SESSION_USER_ID_KEY] = user.id


def logout_user() -> None:
    session.clear()


def api_login_required(*roles: UserRole, company_must_be_approved: bool = False):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = current_user()
            if user is None:
                return jsonify({"error": "Authentication required."}), 401

            if user.account_status != AccountStatus.ACTIVE:
                return jsonify({"error": "Account is not active."}), 403

            if roles and user.role not in roles:
                return jsonify({"error": "You do not have access to this resource."}), 403

            if company_must_be_approved and user.role == UserRole.COMPANY:
                if user.approval_status != ApprovalStatus.APPROVED:
                    return jsonify({"error": "Company approval is required."}), 403

            g.current_user = user
            return view(*args, **kwargs)

        return wrapped

    return decorator
