import time
from fastapi import FastAPI, BackgroundTasks, Request, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import Base, engine, SessionLocal
from app.models import User
from app.background import send_welcome_email
from app.tasks import reindex_tenant

Base.metadata.create_all(engine)
app = FastAPI(title="Background Jobs")


@app.middleware("http")
async def log_time(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    ms = int((time.perf_counter() - start) * 1000)
    print(f"{request.method} {request.url.path} -> {response.status_code} in {ms} ms", flush=True)
    return response


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class UserIn(BaseModel):
    name: str
    email: str
    tenant_id: int = 1


@app.post("/users", status_code=201)
def create_user(data: UserIn, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    user = User(name=data.name, email=data.email, tenant_id=data.tenant_id)
    db.add(user)
    db.commit()
    db.refresh(user)
    background_tasks.add_task(send_welcome_email, user.email)  # runs after the response is sent
    return {"id": user.id, "email": user.email}


@app.post("/tenants/{tenant_id}/reindex", status_code=202)
def start_reindex(tenant_id: int):
    result = reindex_tenant.delay(tenant_id)  # sent to Celery worker
    return {"task_id": result.id, "status": "queued"}