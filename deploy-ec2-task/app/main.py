import os
import httpx
import psycopg2
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="RAG API - EC2 Deploy")

DATABASE_URL = os.environ["DATABASE_URL"]
OLLAMA_URL = os.environ["OLLAMA_URL"]
OLLAMA_MODEL = os.environ["OLLAMA_MODEL"]


def get_conn():
    return psycopg2.connect(DATABASE_URL, connect_timeout=3)


class Question(BaseModel):
    question: str


@app.get("/health")
def health():
    db = "error"
    llm = "error"
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        conn.close()
        db = "ok"
    except Exception:
        pass
    try:
        r = httpx.get(f"{OLLAMA_URL}/api/tags", timeout=3)
        names = [m["name"] for m in r.json().get("models", [])]
        if r.status_code == 200 and any(n.startswith(OLLAMA_MODEL) for n in names):
            llm = "ok"
    except Exception:
        pass
    status = "ok" if db == "ok" and llm == "ok" else "degraded"
    return {"status": status, "db": db, "llm": llm}


@app.post("/ask")
def ask(body: Question):
    r = httpx.post(
        f"{OLLAMA_URL}/api/generate",
        json={"model": OLLAMA_MODEL, "prompt": body.question, "stream": False},
        timeout=180,
    )
    answer = r.json().get("response", "")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "CREATE TABLE IF NOT EXISTS questions "
        "(id SERIAL PRIMARY KEY, question TEXT, answer TEXT, created_at TIMESTAMP DEFAULT NOW())"
    )
    cur.execute("INSERT INTO questions (question, answer) VALUES (%s, %s)", (body.question, answer))
    conn.commit()
    conn.close()
    return {"question": body.question, "answer": answer}