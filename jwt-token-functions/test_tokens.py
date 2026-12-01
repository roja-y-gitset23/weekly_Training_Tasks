import base64
import json

from fastapi import HTTPException

from db import SessionLocal
from db import User
from auth import verify_password, create_access_token, decode_token


def tamper(token: str) -> str:
    """Replace the payload with a forged one but keep the old signature."""
    header, payload, signature = token.split(".")
    data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    data["sub"] = "admin"
    forged = base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")
    return f"{header}.{forged}.{signature}"


db = SessionLocal()
user = db.query(User).filter_by(username="arun").first()
db.close()

# Login check against the hashed password in the database
assert verify_password("arun@123", user.hashed_password)

# 1. Valid token
token = create_access_token({"sub": user.username}, expires_minutes=30)
print("Token created (30 min)")
print("Decoded:", decode_token(token))

# 2. Expired token
expired = create_access_token({"sub": user.username}, expires_minutes=-1)
try:
    decode_token(expired)
except HTTPException as e:
    print(f"Expired token -> {e.status_code} {e.detail}")

# 3. Tampered token
try:
    decode_token(tamper(token))
except HTTPException as e:
    print(f"Tampered token -> {e.status_code} {e.detail}")