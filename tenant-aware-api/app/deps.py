import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    cred_error = HTTPException(status_code=401, detail="Invalid or expired token",
                               headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        raise cred_error

    username = payload.get("sub")
    tenant_id = payload.get("tenant_id")  # read tenant from the JWT
    if username is None or tenant_id is None:
        raise cred_error

    user = db.query(User).filter(User.username == username,
                                 User.tenant_id == tenant_id).first()
    if user is None:
        raise cred_error
    return user  # user.tenant_id is now trusted