from flask import current_app

from backend.extensions import db
from backend.models import AccountStatus, ApprovalStatus, User, UserRole


def bootstrap_database() -> None:
    db.create_all()
    seed_admin_user()


def seed_admin_user() -> User:
    admin_email = current_app.config["ADMIN_EMAIL"]
    admin = User.query.filter_by(email=admin_email).first()
    if admin is not None:
        return admin

    admin = User(
        full_name=current_app.config["ADMIN_NAME"],
        email=admin_email,
        role=UserRole.ADMIN,
        approval_status=ApprovalStatus.APPROVED,
        account_status=AccountStatus.ACTIVE,
    )
    admin.set_password(current_app.config["ADMIN_PASSWORD"])

    db.session.add(admin)
    db.session.commit()
    return admin


def register_cli_commands(app) -> None:
    @app.cli.command("init-db")
    def init_db_command():
        """Create tables and seed the admin account."""
        with app.app_context():
            bootstrap_database()
        print("Database initialized and admin user seeded.")
