import jwt
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import APP_URL
from app.security import verify_password, create_access_token, decode_token

engine = create_engine(APP_URL)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")
app = FastAPI(title="RLS Tenant API")


class DocumentIn(BaseModel):
    title: str
    content: str


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    err = HTTPException(status_code=401, detail="Invalid or expired token",
                        headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        raise err
    if payload.get("sub") is None or payload.get("tenant_id") is None:
        raise err
    return {"username": payload["sub"], "tenant_id": int(payload["tenant_id"])}


def get_tenant_db(user: dict = Depends(get_current_user)):
    """Start of every request: SET LOCAL app.tenant_id from the JWT."""
    db = Session(engine)
    try:
        db.execute(text(f"SET LOCAL app.tenant_id = {int(user['tenant_id'])}"))
        yield db
    finally:
        db.rollback()
        db.close()


@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends()):
    with Session(engine) as db:   # users table has no RLS
        row = db.execute(
            text("SELECT username, hashed_password, tenant_id FROM users WHERE username = :u"),
            {"u": form.username},
        ).first()
    if not row or not verify_password(form.password, row.hashed_password):
        raise HTTPException(status_code=401, detail="Wrong username or password")
    return {"access_token": create_access_token(row.username, row.tenant_id),
            "token_type": "bearer"}


@app.get("/documents")
def list_documents(user: dict = Depends(get_current_user), db: Session = Depends(get_tenant_db)):
    rows = db.execute(
        text("SELECT id, title, tenant_id FROM documents WHERE tenant_id = :t ORDER BY id"),
        {"t": user["tenant_id"]},
    ).all()
    return [dict(r._mapping) for r in rows]


@app.get("/documents/{doc_id}")
def get_document(doc_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_tenant_db)):
    row = db.execute(
        text("SELECT id, title, content FROM documents WHERE id = :id AND tenant_id = :t"),
        {"id": doc_id, "t": user["tenant_id"]},
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Document not found")
    return dict(row._mapping)


@app.post("/documents", status_code=201)
def create_document(body: DocumentIn, user: dict = Depends(get_current_user),
                    db: Session = Depends(get_tenant_db)):
    row = db.execute(
        text("INSERT INTO documents (title, content, tenant_id) VALUES (:ti, :c, :t) "
             "RETURNING id, title"),
        {"ti": body.title, "c": body.content, "t": user["tenant_id"]},
    ).first()
    db.commit()
    return dict(row._mapping)


@app.get("/debug/no-filter")
def no_filter(db: Session = Depends(get_tenant_db)):
    """DELIBERATE BUG for the demo: the developer forgot the tenant filter."""
    rows = db.execute(text("SELECT id, title, tenant_id FROM documents ORDER BY id")).all()
    return [dict(r._mapping) for r in rows]