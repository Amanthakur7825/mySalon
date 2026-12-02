"""WSGI entrypoint alias for hosts defaulting to `gunicorn app:app`."""
from salon_project.wsgi import application as app

__all__ = ['app']
