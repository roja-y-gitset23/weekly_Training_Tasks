import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "outputs"
OUT_DIR.mkdir(exist_ok=True)
AUDIT_FILE = OUT_DIR / "audit.jsonl"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
RAG_REPO_PATH = os.getenv("RAG_REPO_PATH", "")
APPROVE_MODE = os.getenv("APPROVE_MODE", "script")
MAX_ITERATIONS = 8
MAX_INPUT_CHARS = 1000