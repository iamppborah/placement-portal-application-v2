from project_settings import AppSettings


class Config:
    SECRET_KEY = AppSettings.SECRET_KEY
    SQLALCHEMY_DATABASE_URI = AppSettings.DATABASE_URI
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    APP_NAME = AppSettings.APP_NAME
    API_PREFIX = AppSettings.API_PREFIX

    ADMIN_NAME = AppSettings.ADMIN_NAME
    ADMIN_EMAIL = AppSettings.ADMIN_EMAIL
    ADMIN_PASSWORD = AppSettings.ADMIN_PASSWORD
