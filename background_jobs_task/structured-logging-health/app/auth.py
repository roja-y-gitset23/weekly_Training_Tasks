import os
import time
import jwt
from dotenv import load_dotenv

load_dotenv()
SECRET = os.getenv("JWT_SECRET")
ALGO = "HS256"


def create_token(user_id: int, tenant_id: int) -> str:
    payload = {"sub": str(user_id), "tenant_id": tenant_id, "exp": int(time.time()) + 3600}
    return jwt.encode(payload, SECRET, algorithm=ALGO)


def decode_token(token: str):
    """Returns (user_id, tenant_id) or (None, None) if the token is missing or invalid."""
    try:
        data = jwt.decode(token, SECRET, algorithms=[ALGO])
        return int(data["sub"]), data["tenant_id"]
    except Exception:
        return None, None