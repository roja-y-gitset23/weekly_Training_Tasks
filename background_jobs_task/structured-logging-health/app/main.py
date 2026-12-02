from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.models import User
from app.auth import create_token
from app.llm import ask_llm, check_llm
from app.middleware import request_logger

app = FastAPI(title="Structured Logging and Health Check")
app.middleware("http")(request_logger)


class LoginIn(BaseModel):
    email: str


class ChatIn(BaseModel):
    message: str


@app.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    # Demo login (email only) just to get a token with user_id and tenant_id
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"access_token": create_token(user.id, user.tenant_id), "token_type": "bearer"}


@app.post("/chat")
def chat(data: ChatIn, request: Request):
    if request.state.user_id is None:
        raise HTTPException(status_code=401, detail="Missing or invalid token")
    try:
        reply = ask_llm(data.message)
    except Exception:
        raise HTTPException(status_code=502, detail="LLM call failed")
    return {"reply": reply, "request_id": request.state.request_id}


@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    llm_ok = check_llm()
    all_ok = db_ok and llm_ok
    body = {
        "status": "ok" if all_ok else "error",
        "db": "ok" if db_ok else "fail",
        "llm": "ok" if llm_ok else "fail",
    }
    return JSONResponse(body, status_code=200 if all_ok else 503)