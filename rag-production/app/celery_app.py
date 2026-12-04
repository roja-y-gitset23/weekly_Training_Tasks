from celery import Celery

from .config import REDIS_URL
from .logging_conf import setup_logging

setup_logging()

celery = Celery("rag", broker=REDIS_URL, backend=REDIS_URL, include=["app.tasks"])
celery.conf.update(worker_hijack_root_logger=False, task_track_started=True)