import logging
import uuid
from pathlib import Path

from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models

from .config import (COLLECTION, EMBED_DIM, EMBED_MODEL, GEMINI_API_KEY,
                     GEMINI_MODEL, QDRANT_URL)

log = logging.getLogger("rag")
_embedder = None


def get_embedder() -> TextEmbedding:
    global _embedder
    if _embedder is None:
        _embedder = TextEmbedding(EMBED_MODEL)
    return _embedder


def get_client() -> QdrantClient:
    return QdrantClient(url=QDRANT_URL)


def ensure_collection():
    client = get_client()
    if not client.collection_exists(COLLECTION):
        client.create_collection(
            COLLECTION,
            vectors_config=models.VectorParams(size=EMBED_DIM, distance=models.Distance.COSINE),
        )


def chunk_text(text: str, size: int = 600, overlap: int = 100):
    chunks, start = [], 0
    while start < len(text):
        chunk = text[start:start + size].strip()
        if chunk:
            chunks.append(chunk)
        start += size - overlap
    return chunks


def ingest_directory(path: str) -> dict:
    ensure_collection()
    client = get_client()
    files = [p for p in Path(path).glob("**/*") if p.suffix.lower() in {".txt", ".md"}]
    total = 0
    for f in files:
        chunks = chunk_text(f.read_text(encoding="utf-8", errors="ignore"))
        if not chunks:
            continue
        vectors = list(get_embedder().embed(chunks))
        points = [
            models.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{f.name}:{i}")),
                vector=v.tolist(),
                payload={"source": f.name, "text": c},
            )
            for i, (c, v) in enumerate(zip(chunks, vectors))
        ]
        client.upsert(COLLECTION, points=points)
        total += len(points)
    log.info("ingest finished", extra={"extra_data": {"files": len(files), "chunks": total}})
    return {"files": len(files), "chunks": total}


def retrieve(question: str, k: int = 4):
    ensure_collection()
    vec = list(get_embedder().embed([question]))[0].tolist()
    result = get_client().query_points(COLLECTION, query=vec, limit=k)
    return [{"source": p.payload["source"], "text": p.payload["text"], "score": round(p.score, 3)}
            for p in result.points]


def generate_answer(question: str, contexts: list) -> str:
    if not contexts:
        return "No documents ingested yet. Call POST /ingest first."
    context_text = "\n\n".join(c["text"] for c in contexts)
    if GEMINI_API_KEY:
        try:
            from google import genai
            client = genai.Client(api_key=GEMINI_API_KEY)
            prompt = (
                "Answer the question using ONLY the context. If the answer is not in the "
                "context, say you don't know. Be concise.\n\n"
                f"Context:\n{context_text}\n\nQuestion: {question}\nAnswer:"
            )
            return client.models.generate_content(model=GEMINI_MODEL, contents=prompt).text.strip()
        except Exception:
            log.exception("LLM call failed, falling back to retrieved passage")
    return "(No LLM key set) Most relevant passage: " + contexts[0]["text"]