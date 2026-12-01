from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import User, Document, Chat
from app.security import verify_password, create_access_token
from app.deps import get_current_user

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Tenant-Aware API")


class DocumentIn(BaseModel):
    title: str
    content: str


class ChatIn(BaseModel):
    message: str


@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form.username).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Wrong username or password")
    token = create_access_token(user.username, user.tenant_id)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"username": user.username, "tenant_id": user.tenant_id}


@app.get("/documents")
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = db.query(Document).filter(Document.tenant_id == user.tenant_id).all()
    return [{"id": d.id, "title": d.title} for d in docs]


@app.get("/documents/{doc_id}")
def get_document(doc_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id,
                                    Document.tenant_id == user.tenant_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"id": doc.id, "title": doc.title, "content": doc.content}


@app.post("/documents", status_code=201)
def create_document(body: DocumentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = Document(title=body.title, content=body.content, tenant_id=user.tenant_id)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return {"id": doc.id, "title": doc.title}


@app.get("/chats")
def list_chats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    chats = db.query(Chat).filter(Chat.tenant_id == user.tenant_id).all()
    return [{"id": c.id, "message": c.message} for c in chats]


@app.post("/chats", status_code=201)
def create_chat(body: ChatIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    chat = Chat(message=body.message, user_id=user.id, tenant_id=user.tenant_id)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return {"id": chat.id, "message": chat.message}


@app.get("/chats/{chat_id}")
def get_chat(chat_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.tenant_id == user.tenant_id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return {"id": chat.id, "message": chat.message}