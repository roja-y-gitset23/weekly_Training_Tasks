from fastapi import FastAPI

app = FastAPI(title="Compose Stack API")


@app.get("/health")
def health():
    return {"status": "ok"}