from jose import jwt
from datetime import datetime, timedelta, timezone

SECRET_KEY = "my-secret-key"
ALGORITHM = "HS256"

def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(minutes=30)

    to_encode.update({"exp": expire})

    token = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token

token = create_access_token({
    "sub": "user123",
    "tenant_id": "company101"
})

print(token)