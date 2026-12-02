import os
from dotenv import load_dotenv
from celery import Celery
from celery.schedules import crontab

load_dotenv()
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery("jobs", broker=REDIS_URL, backend=REDIS_URL, include=["app.tasks"])

celery_app.conf.update(
    timezone="Asia/Kolkata",
    worker_redirect_stdouts=False,  # keep our print lines clean
)

demo = os.getenv("BEAT_DEMO", "0") == "1"
celery_app.conf.beat_schedule = {
    "nightly-reindex-all-tenants": {
        "task": "app.tasks.reindex_all_tenants",
        "schedule": 60.0 if demo else crontab(hour=2, minute=0),  # every night at 02:00
    }
}