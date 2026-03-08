from app_factory import create_app
from celery_app import celery_app, init_celery


flask_app = create_app()
init_celery(flask_app)
