from celery import Celery

from apps.worker.celery_app import make_celery
from core.config import get_settings
from core.db.engine import create_db_engine, make_session_factory

_settings = get_settings()
_engine = create_db_engine(_settings.database_url) if _settings.database_url else None
celery: Celery = make_celery(
    _settings, make_session_factory(_engine) if _engine is not None else None
)
