import os
import psycopg2
from fastapi import FastAPI
from pydantic import BaseModel
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from app.tasks import get_conn, write_note

app = FastAPI(title="Compose Operations API")


class Note(BaseModel):
    text: str


def qdrant():
    return QdrantClient(
        host=os.environ["QDRANT_HOST"], port=int(os.environ["QDRANT_PORT"])
    )


@app.on_event("startup")
def init_db():
    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute(
            """CREATE TABLE IF NOT EXISTS notes (
                id SERIAL PRIMARY KEY,
                text TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'api',
                created_at TIMESTAMP DEFAULT NOW()
            )"""
        )
    conn.close()
    print("[api] database ready")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/notes")
def add_note(note: Note):
    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute("INSERT INTO notes (text) VALUES (%s)", (note.text,))
    conn.close()
    return {"saved": note.text}


@app.get("/notes")
def list_notes():
    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute("SELECT id, text, source FROM notes ORDER BY id")
        rows = cur.fetchall()
    conn.close()
    return [{"id": r[0], "text": r[1], "source": r[2]} for r in rows]


@app.post("/tasks/note")
def queue_note(note: Note):
    result = write_note.delay(note.text)
    return {"task_id": result.id, "status": "queued"}


@app.post("/qdrant/collections/{name}")
def create_collection(name: str):
    client = qdrant()
    names = [c.name for c in client.get_collections().collections]
    if name not in names:
        client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=4, distance=Distance.COSINE),
        )
    return {"collection": name}


@app.get("/qdrant/collections")
def list_collections():
    return [c.name for c in qdrant().get_collections().collections]