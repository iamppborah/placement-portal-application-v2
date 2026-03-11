from __future__ import annotations

from celery import Celery, Task
from celery.schedules import crontab


celery_app = Celery("placement_portal_application_v2")


class FlaskTask(Task):
    def __call__(self, *args, **kwargs):
        flask_app = getattr(celery_app, "flask_app", None)
        if flask_app is None:
            raise RuntimeError("Celery Flask app is not initialized.")

        with flask_app.app_context():
            return self.run(*args, **kwargs)


def init_celery(flask_app) -> Celery:
    celery_app.flask_app = flask_app
    celery_app.conf.update(
        broker_url=flask_app.config["CELERY_BROKER_URL"],
        result_backend=flask_app.config["CELERY_RESULT_BACKEND"],
        task_always_eager=flask_app.config["CELERY_TASK_ALWAYS_EAGER"],
        task_store_eager_result=flask_app.config["CELERY_TASK_STORE_EAGER_RESULT"],
        timezone=flask_app.config["CELERY_TIMEZONE"],
        beat_schedule={
            "daily-deadline-reminders": {
                "task": "backend.jobs.tasks.send_daily_deadline_reminders",
                "schedule": crontab(
                    hour=flask_app.config["DAILY_REMINDER_HOUR"],
                    minute=flask_app.config["DAILY_REMINDER_MINUTE"],
                ),
            },
            "monthly-admin-report": {
                "task": "backend.jobs.tasks.generate_monthly_admin_report",
                "schedule": crontab(
                    day_of_month=1,
                    hour=flask_app.config["MONTHLY_REPORT_HOUR"],
                    minute=flask_app.config["MONTHLY_REPORT_MINUTE"],
                ),
            },
        },
    )

    celery_app.Task = FlaskTask
    celery_app.set_default()
    celery_app.autodiscover_tasks(["backend.jobs"])
    return celery_app
