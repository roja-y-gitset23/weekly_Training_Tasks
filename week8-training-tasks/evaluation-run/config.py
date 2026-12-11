import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY", "")
BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")

# USD per 1 million tokens. Copy the real prices from the Google AI pricing page.
PRICE_IN = float(os.getenv("PRICE_IN_PER_M", "0.30"))
PRICE_OUT = float(os.getenv("PRICE_OUT_PER_M", "2.50"))
DELAY = float(os.getenv("REQUEST_DELAY", "1.0"))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "data", "docs")
GOLDEN_PATH = os.path.join(BASE_DIR, "data", "golden_20.jsonl")
TASKS_PATH = os.path.join(BASE_DIR, "data", "agent_tasks.json")
RESULTS_DIR = os.path.join(BASE_DIR, "results")