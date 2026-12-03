import os
from celery import Celery

redis_url = f"redis://{os.environ['REDIS_HOST']}:{os.environ['REDIS_PORT']}/0"

celery = Celery("worker", broker=redis_url, backend=redis_url, include=["app.tasks"])