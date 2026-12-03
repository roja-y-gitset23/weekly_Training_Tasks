import os
from fastapi import FastAPI

app = FastAPI(title="RAG API")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def root():
    return {"app": os.getenv("APP_NAME", "rag-api")}