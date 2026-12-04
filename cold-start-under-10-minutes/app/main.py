import os
import psycopg2
import redis
from fastapi import FastAPI, Response

app = FastAPI()

def check_db():
    try:
        conn = psycopg2.connect(os.environ["DATABASE_URL"], connect_timeout=2)
        cur = conn.cursor()
        cur.execute("SELECT 1")
        conn.close()
        return "ok"
    except Exception:
        return "down"

def check_cache():
    try:
        redis.Redis.from_url(os.environ["REDIS_URL"], socket_timeout=2).ping()
        return "ok"
    except Exception:
        return "down"

@app.get("/health")
def health(response: Response):
    db, cache = check_db(), check_cache()
    llm = "ok"  # mock LLM check (swap in your Ollama call if you want)
    healthy = db == "ok" and cache == "ok"
    if not healthy:
        response.status_code = 503
    return {"status": "ok" if healthy else "degraded", "db": db, "llm": llm}