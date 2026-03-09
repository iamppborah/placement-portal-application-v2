from backend.cache_store import CacheStore
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()
cache = CacheStore()
