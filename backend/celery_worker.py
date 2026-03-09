from backend.app_factory import create_app
from backend.celery_app import celery_app, init_celery


flask_app = create_app()
init_celery(flask_app)
