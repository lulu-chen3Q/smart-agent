# app/tasks/__init__.py
"""Celery async task package.

Task modules are loaded via ``celery_app.autodiscover_tasks`` to avoid
circular imports when ``app.celery_app`` is initializing.
"""

__all__: list[str] = []
