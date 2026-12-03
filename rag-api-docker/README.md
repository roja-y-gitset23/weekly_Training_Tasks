# Docker Tasks: RAG API

A small FastAPI app (`GET /health` returns `{"status":"ok"}`) packaged with Docker in two ways.

| | Task 1 | Task 2 |
|---|---|---|
| Folder | `rag-api-docker/` | `rag-api-multistage/` |
| Topic | Dockerfile for the API | Multi-stage build and non-root user |
| Image name | `rag-api:1.0` | `rag-api:single` and `rag-api:multi` |
| What you prove | Build and run works, layer caching | Smaller image, runs as `appuser`, no secrets in the image |

## Folder layout

```
docker-tasks/
├── README.md
├── rag-api-docker/            <- Task 1
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py
│   ├── .dockerignore
│   ├── .env
│   ├── Dockerfile
│   └── requirements.txt
└── rag-api-multistage/        <- Task 2
    ├── app/
    │   ├── __init__.py
    │   └── main.py
    ├── .dockerignore
    ├── .env
    ├── Dockerfile             (multi-stage, non-root)
    ├── Dockerfile.single      (single-stage, only for size comparison)
    └── requirements.txt
```

## Before you start

1. Install and start Docker Desktop.
2. Check it works (PowerShell):

```powershell
docker --version
docker run hello-world
```

You should see `Hello from Docker!`.

---

# Task 1: Dockerfile for the API

## Goal

Package the API in a Docker image, run it, and understand layer caching.

## Files

**requirements.txt**
```
fastapi==0.115.0
uvicorn[standard]==0.30.6
```

**app/main.py**
```python
import os
from fastapi import FastAPI

app = FastAPI(title="RAG API")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def root():
    return {"app": os.getenv("APP_NAME", "rag-api")}
```

**.env**
```
APP_NAME=rag-api
GEMINI_API_KEY=dummy-key-for-demo
```

**.dockerignore**
```
venv
.venv
.git
.env
__pycache__
*.pyc
```

**Dockerfile**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Run it

```powershell
cd rag-api-docker

$env:DOCKER_BUILDKIT=0
docker build -t rag-api:1.0 .

docker run -d --name rag-api -p 8000:8000 --env-file .env rag-api:1.0
curl.exe http://localhost:8000/health
```

## Expected output

```
Successfully tagged rag-api:1.0
GET http://localhost:8000/health -> {"status":"ok"}
```

`$env:DOCKER_BUILDKIT=0` makes Docker print the classic "Successfully tagged" line. Newer Docker prints `naming to docker.io/library/rag-api:1.0` instead, and the image is the same.

## Check size and layers

```powershell
docker images rag-api:1.0
docker history rag-api:1.0
```

Layer order: base image, `WORKDIR`, `COPY requirements.txt`, `RUN pip install`, `COPY . .`, `CMD`.

## Why is requirements.txt copied first?

Docker caches each layer. If a layer changes, that layer and all layers after it are rebuilt.

- Dependencies rarely change. Code changes often.
- Copying `requirements.txt` first means the slow `pip install` layer stays cached when only code changes.
- If `COPY . .` came first, every code edit would reinstall all packages.

Try it: edit `app/main.py`, rebuild, and see `Using cache` on the `pip install` step.

## Cleanup

```powershell
docker stop rag-api
docker rm rag-api
```

---

# Task 2: Multi-stage build and non-root user

## Goal

Make the image smaller, run it as a non-root user, and prove no secrets are inside it.

## Files

Use the same `app/main.py`, `.env` and `.dockerignore` as Task 1, with one change: add `Dockerfile.single` to `.dockerignore`.

**requirements.txt** (heavier packages so the size difference is visible)
```
fastapi==0.115.0
uvicorn[standard]==0.30.6
numpy==1.26.4
pandas==2.2.2
scikit-learn==1.5.1
```

**.env**
```
APP_NAME=rag-api
GEMINI_API_KEY=super-secret-demo-key-123
```

**Dockerfile.single** (the "before" image)
```dockerfile
FROM python:3.11

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Dockerfile** (the "after" image: multi-stage and non-root)
```dockerfile
# ---------- Stage 1: builder ----------
FROM python:3.11-slim AS builder

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---------- Stage 2: runtime ----------
FROM python:3.11-slim

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN useradd -m appuser

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY --chown=appuser:appuser app ./app

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

The builder stage installs packages. The runtime stage copies only the finished environment and your code, so build leftovers never reach the final image.

## Step 1: Build both images and compare sizes

```powershell
cd rag-api-multistage

docker build -f Dockerfile.single -t rag-api:single .
docker build -t rag-api:multi .

docker images rag-api
```

Expected result:

```
Single stage: 1.1 GB | Multi-stage: 420 MB
```

Your exact numbers will differ a little. Expect about 1.1 GB for single-stage and about 400 to 450 MB for multi-stage, and write down what you see.

## Step 2: Run and check the app

```powershell
docker run -d --name rag-api-multi -p 8000:8000 --env-file .env rag-api:multi
curl.exe http://localhost:8000/health
```

Expected: `{"status":"ok"}`

## Step 3: Prove it is not root

```powershell
docker exec rag-api-multi whoami
```

Expected:

```
appuser
```

## Step 4: Prove no secrets are in the image

```powershell
docker history --no-trunc rag-api:multi | Select-String "super-secret"
docker inspect rag-api:multi --format "{{.Config.Env}}" | Select-String "super-secret"
```

Both commands print nothing. The secret is only in `.env`, which is ignored at build time and passed at run time with `--env-file`.

## Cleanup

```powershell
docker stop rag-api-multi
docker rm rag-api-multi
```

---

# Key points to remember

| Idea | Why it matters |
|---|---|
| Copy `requirements.txt` first | The slow install step stays cached, so rebuilds are fast |
| `.dockerignore` | Keeps `.env`, `.git`, `venv` and cache files out of the image |
| Multi-stage build | Smaller image and less attack surface |
| `USER appuser` | A hacked app does not get root access |
| `--env-file` at run time | Secrets never end up in image layers or `docker history` |

