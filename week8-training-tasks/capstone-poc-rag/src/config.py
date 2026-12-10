import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "data" / "client_docs"
STORE_DIR = ROOT / "storage"
CHROMA_DIR = STORE_DIR / "chroma"
MANIFEST = STORE_DIR / "manifest.json"
STORE_DIR.mkdir(exist_ok=True)

EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
RERANK_MODEL = os.getenv("RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
USE_RERANKER = os.getenv("USE_RERANKER", "true").lower() == "true"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

CHUNK_SIZE = 800      # characters
CHUNK_OVERLAP = 150
COLLECTION = "client_docs"