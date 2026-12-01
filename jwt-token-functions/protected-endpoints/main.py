from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db, User
from deps import get_current_user, require_role
from security import verify_password, create_access_token

app = FastAPI(title="Protected Endpoints")


class ChatRequest(BaseModel):
    message: str


@app.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter_by(username=form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token({"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/me")
def me(current_user: User = Depends(get_current_user)):
    return {"username": current_user.username}


@app.post("/chat")
def chat(
    body: ChatRequest,
    current_user: User = Depends(require_role("user", "admin")),
):
    return {"reply": f"Hello {current_user.username}, you said: {body.message}"}