import os
import time
from dotenv import load_dotenv
from google import genai

load_dotenv()
CACHE_SECONDS = 30
_cache = {"ts": 0.0, "ok": None}


def _call(prompt: str) -> str:
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    return client.models.generate_content(model=model, contents=prompt).text


def ask_llm(message: str) -> str:
    return _call(message)


def check_llm() -> bool:
    """Small test call, cached for 30 seconds so /health stays fast and cheap."""
    now = time.time()
    if _cache["ok"] is not None and now - _cache["ts"] < CACHE_SECONDS:
        return _cache["ok"]
    try:
        _call("Reply with the single word: ok")
        ok = True
    except Exception:
        ok = False
    _cache["ts"], _cache["ok"] = now, ok
    return ok