import json, re, time
from google import genai
from google.genai import errors
from agent.config import GEMINI_API_KEY, GEMINI_MODEL

_client = None

def ask_json(prompt: str, max_retries: int = 5) -> dict:
    global _client
    if _client is None:
        _client = genai.Client(api_key=GEMINI_API_KEY)

    for attempt in range(max_retries):
        try:
            r = _client.models.generate_content(
                model=GEMINI_MODEL, contents=prompt,
                config={"temperature": 0.0, "response_mime_type": "application/json"},
            )
            time.sleep(4)   # stay under 15 requests/minute
            text = (r.text or "").strip()
            text = re.sub(r"^```json|```$", "", text).strip()
            return json.loads(text)
        except errors.ClientError as e:
            if getattr(e, "code", None) != 429 or attempt == max_retries - 1:
                raise
            m = re.search(r"retry in ([\d.]+)s", str(e))
            wait = float(m.group(1)) + 2 if m else 20 * (attempt + 1)
            print(f"  Rate limit hit, waiting {wait:.0f}s...")
            time.sleep(wait)