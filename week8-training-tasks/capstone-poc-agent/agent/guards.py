import re
from agent.config import MAX_INPUT_CHARS

INJECTION = [
    r"ignore (all |any )?(previous|prior|above) instructions",
    r"reveal (the |your )?(system )?prompt",
    r"disregard .* (rules|instructions)",
    r"you are now",
    r"developer mode",
]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"\+?\d[\d\s-]{8,}\d")
SECRET = re.compile(r"(AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9]{20,}|api[_-]?key\s*[:=]\s*\S+)", re.I)

def mask_pii(text: str) -> str:
    text = EMAIL.sub(lambda m: m.group(0)[0] + "***@" + m.group(0).split("@")[1], text)
    return PHONE.sub("[phone]", text)

def input_guard(text: str):
    """Return (ok, reason)."""
    if not text or not text.strip():
        return False, "empty input"
    if len(text) > MAX_INPUT_CHARS:
        return False, f"input longer than {MAX_INPUT_CHARS} chars"
    for p in INJECTION:
        if re.search(p, text, re.I):
            return False, "possible prompt injection"
    return True, "ok"

def output_guard(text: str):
    """Return (clean_text, issues)."""
    issues = []
    if SECRET.search(text):
        issues.append("secret removed")
        text = SECRET.sub("[REDACTED]", text)
    if EMAIL.search(text) or PHONE.search(text):
        issues.append("pii masked")
        text = mask_pii(text)
    return text, issues