import re, time
from google import genai
from google.genai import errors
from src.config import GEMINI_API_KEY, GEMINI_MODEL

_client = None

def generate(prompt: str, max_retries: int = 5) -> str:
    global _client
    if _client is None:
        _client = genai.Client(api_key=GEMINI_API_KEY)

    for attempt in range(max_retries):
        try:
            r = _client.models.generate_content(
                model=GEMINI_MODEL, contents=prompt,
                config={"temperature": 0.0},
            )
            return (r.text or "").strip()
        except errors.ClientError as e:
            if getattr(e, "code", None) != 429 or attempt == max_retries - 1:
                raise
            # use the delay Google suggests ("retry in 54s"), else back off
            m = re.search(r"retry in ([\d.]+)s", str(e))
            wait = float(m.group(1)) + 2 if m else 20 * (attempt + 1)
            print(f"  Rate limit hit, waiting {wait:.0f}s (attempt {attempt + 1}/{max_retries})...")
            time.sleep(wait)