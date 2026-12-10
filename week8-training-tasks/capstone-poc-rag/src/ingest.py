import hashlib, json, re
from datetime import datetime, timezone
from pathlib import Path

import chromadb
from pypdf import PdfReader
from docx import Document
from sentence_transformers import SentenceTransformer

from src.config import *

_model = None
def embedder():
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBED_MODEL)
    return _model

def get_collection():
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})

def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_pages(path: Path):
    """Return list of (page_number, text)."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        return [(i + 1, p.extract_text() or "") for i, p in enumerate(PdfReader(str(path)).pages)]
    if ext == ".docx":
        return [(1, "\n".join(p.text for p in Document(str(path)).paragraphs))]
    return [(1, path.read_text(encoding="utf-8", errors="ignore"))]

def chunk(text: str):
    text = re.sub(r"\s+", " ", text).strip()
    out, i = [], 0
    while i < len(text):
        out.append(text[i:i + CHUNK_SIZE])
        i += CHUNK_SIZE - CHUNK_OVERLAP
    return [c for c in out if len(c) > 40]

def load_manifest():
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}

def ingest():
    col = get_collection()
    manifest = load_manifest()
    files = [p for p in DOCS_DIR.rglob("*") if p.suffix.lower() in {".pdf", ".txt", ".md", ".docx"}]
    stats = {"new": 0, "updated": 0, "skipped": 0, "deleted": 0}

    # remove docs that no longer exist
    current = {p.name for p in files}
    for name in list(manifest):
        if name not in current:
            col.delete(where={"source": name})
            del manifest[name]
            stats["deleted"] += 1

    for path in files:
        h = file_hash(path)
        old = manifest.get(path.name)
        if old and old["hash"] == h:
            stats["skipped"] += 1
            continue
        if old:                                   # changed -> delete old chunks
            col.delete(where={"source": path.name})
            stats["updated"] += 1
        else:
            stats["new"] += 1

        ids, docs, metas = [], [], []
        for page, text in read_pages(path):
            for n, c in enumerate(chunk(text)):
                ids.append(f"{path.name}-p{page}-c{n}")
                docs.append(c)
                metas.append({
                    "source": path.name, "page": page, "chunk": n,
                    "doc_type": path.suffix.lower().strip("."),
                    "file_hash": h,
                    "ingested_at": datetime.now(timezone.utc).isoformat(),
                })
        if docs:
            embs = embedder().encode(docs, normalize_embeddings=True).tolist()
            col.add(ids=ids, documents=docs, embeddings=embs, metadatas=metas)
        manifest[path.name] = {"hash": h, "chunks": len(docs)}

    MANIFEST.write_text(json.dumps(manifest, indent=2))
    print("Ingest done:", stats)
    return stats

if __name__ == "__main__":
    ingest()