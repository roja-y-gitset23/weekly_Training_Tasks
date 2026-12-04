import logging
import time
import uuid
from contextlib import asynccontextmanager

import redis
from celery.result import AsyncResult
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy import text

from .auth import create_token, get_current_user, hash_password, verify_password
from .celery_app import celery
from .config import ADMIN_PASSWORD, ADMIN_USER, REDIS_URL
from .db import ChatLog, SessionLocal, User, engine, init_db
from .logging_conf import setup_logging
from .rag import ensure_collection, generate_answer, get_client, retrieve
from .tasks import ingest_documents

setup_logging()
log = logging.getLogger("api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with SessionLocal() as db:
        if not db.query(User).filter_by(username=ADMIN_USER).first():
            db.add(User(username=ADMIN_USER, password_hash=hash_password(ADMIN_PASSWORD)))
            db.commit()
    for _ in range(30):  # wait for Qdrant to be ready
        try:
            ensure_collection()
            break
        except Exception:
            time.sleep(2)
    log.info("startup complete")
    yield


app = FastAPI(title="RAG Production API", lifespan=lifespan)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000)
    log.info("request", extra={"extra_data": {
        "request_id": request_id, "method": request.method, "path": request.url.path,
        "status": response.status_code, "duration_ms": duration_ms}})
    response.headers["X-Request-ID"] = request_id
    return response


class ChatRequest(BaseModel):
    question: str


@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends()):
    with SessionLocal() as db:
        user = db.query(User).filter_by(username=form.username).first()
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(401, "Incorrect username or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return {"access_token": create_token(user.username), "token_type": "bearer"}


@app.get("/health")
def health():
    status = {"db": "ok", "redis": "ok", "qdrant": "ok"}
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        status["db"] = "down"
    try:
        redis.Redis.from_url(REDIS_URL).ping()
    except Exception:
        status["redis"] = "down"
    try:
        get_client().get_collections()
    except Exception:
        status["qdrant"] = "down"
    healthy = all(v == "ok" for v in status.values())
    return JSONResponse({"status": "ok" if healthy else "degraded", **status},
                        status_code=200 if healthy else 503)


@app.post("/ingest")
def ingest(user: str = Depends(get_current_user)):
    task = ingest_documents.delay()
    return {"task_id": task.id, "status": "queued"}


@app.get("/ingest/{task_id}")
def ingest_status(task_id: str, user: str = Depends(get_current_user)):
    res = AsyncResult(task_id, app=celery)
    return {"task_id": task_id, "status": res.status,
            "result": res.result if res.successful() else None}


@app.post("/chat")
def chat(req: ChatRequest, user: str = Depends(get_current_user)):
    contexts = retrieve(req.question)
    answer = generate_answer(req.question, contexts)
    with SessionLocal() as db:
        db.add(ChatLog(username=user, question=req.question, answer=answer))
        db.commit()
    return {"answer": answer,
            "sources": [{"source": c["source"], "score": c["score"]} for c in contexts]}