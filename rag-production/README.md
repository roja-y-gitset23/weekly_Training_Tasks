# Production-Ready RAG System (Docker Compose)

A containerised Retrieval-Augmented Generation (RAG) API. Upload nothing, run one command, and ask questions about your documents.

**Branch:** `feature/production`

| | |
|---|---|
| **API** | FastAPI (JWT login, `/health`, JSON logging) |
| **Vector store** | Qdrant (replaces Chroma) |
| **Database** | PostgreSQL (users and chat logs) |
| **Queue** | Redis + Celery worker (document ingestion) |
| **Embeddings** | `BAAI/bge-small-en-v1.5` via fastembed (runs locally, no API key) |
| **LLM** | Google Gemini (falls back to the best retrieved passage if no key is set) |

---

## 1. Architecture

```
                 +------------------+
  Client  ---->  |  api (FastAPI)   |  <-- port 8000 (only public port)
 (Swagger/curl)  |  JWT, /health    |
                 +----+--------+----+
                      |        |
        +-------------+        +---------------+
        v                                      v
 +-------------+   queue    +---------+   +-----------+
 |  PostgreSQL |   job      |  Redis  |   |  Qdrant   |
 | users, logs |            | (broker)|   | vectors   |
 +-------------+            +----+----+   +-----^-----+
                                 |              |
                                 v              |
                         +---------------+      |
                         | worker        |------+
                         | (Celery)      |  chunk, embed, upsert
                         +---------------+
```

**Flow:** `POST /ingest` queues a Celery job. The worker chunks the files in `data/docs/`, embeds them and stores the vectors in Qdrant. `POST /chat` embeds the question, searches Qdrant, and sends the top passages to Gemini to write the answer.

---

## 2. Project structure

```
rag-production/
├── docker-compose.yml        # 5 services: api, worker, db, redis, qdrant
├── Dockerfile                # multi-stage build, non-root user
├── .dockerignore
├── .gitignore
├── .env.example              # copy to .env
├── requirements.txt
├── README.md
├── app/
│   ├── __init__.py
│   ├── config.py             # environment settings
│   ├── logging_conf.py       # JSON logging
│   ├── db.py                 # SQLAlchemy models (User, ChatLog)
│   ├── auth.py               # bcrypt + JWT
│   ├── rag.py                # Qdrant, embeddings, retrieval, LLM answer
│   ├── celery_app.py         # Celery configuration
│   ├── tasks.py              # ingest_documents task
│   └── main.py               # FastAPI endpoints
├── data/
│   └── docs/
│       └── handbook.txt      # sample document
├── scripts/
│   └── test_questions.py     # runs the 5 test questions
└── screenshots/              # proof for submission
```

---

## 3. Requirements mapping

| Task requirement | How it is done |
|---|---|
| Production-ready on `feature/production` | Work is committed on that branch |
| Compose: FastAPI + PostgreSQL + Qdrant + Redis + Celery worker | `docker-compose.yml` runs `api`, `db`, `qdrant`, `redis`, `worker` |
| Replace Chroma with Qdrant | `app/rag.py` uses `qdrant-client` (collection `documents`, cosine, 384 dims) |
| JWT login | `POST /login` returns a bearer token. `/ingest` and `/chat` require it. |
| `/health` | `GET /health` checks the DB, the LLM, Redis and Qdrant |
| JSON logging | Every log line is JSON, with `request_id`, `method`, `path`, `status` and `duration_ms` per request |
| Non-root containers | `api` and `worker` run as `appuser` (UID 1000) |
| `docker compose up -d` from a clean checkout | See Quick start |
| 5 test questions | `scripts/test_questions.py` (see section 6) |

---

## 4. Prerequisites

| Software | Notes |
|---|---|
| **Docker Desktop** (with WSL2 on Windows) | Check with `docker --version` and `docker compose version` |
| **Git** | To clone the repo |
| **Python 3.9+** | Only to run `scripts/test_questions.py` from your laptop |
| **Gemini API key** (optional) | Free at aistudio.google.com. Without it, answers are the best retrieved passage. |

---

## 5. Quick start (clean checkout)

```powershell
# 1. Clone and switch branch
git clone <your-repo-url> rag-production
cd rag-production
git checkout feature/production

# 2. Create the environment file
copy .env.example .env        # then edit the secrets and add GEMINI_API_KEY

# 3. Build and start all 5 services
docker compose up -d --build

# 4. Check everything is up (first build takes a few minutes)
docker compose ps
curl.exe http://localhost:8000/health
```

Expected health output when everything is healthy:

```json
{"status":"ok","db":"ok","llm":"ok"}
```

If a component is down, its name is added to the JSON (for example `"redis":"down"`), `status` becomes `"degraded"`, and the response code is 503. `"llm":"ok"` needs a valid `GEMINI_API_KEY`.

---

## 6. Run the 5 test questions

### Option A: script

```powershell
python scripts/test_questions.py
```

The script logs in, ingests `data/docs/` through the Celery worker, and asks the 5 questions.

### Option B: Swagger UI

1. Open http://localhost:8000/docs
2. Click **Authorize**, log in as `admin` with the `ADMIN_PASSWORD` from your `.env`
3. Run `POST /ingest`, then check `GET /ingest/{task_id}` until the status is `SUCCESS`
4. Run `POST /chat` with each question

### The 5 questions

| # | Question | Expected answer |
|---|---|---|
| 1 | How many days of annual leave do full-time employees get? | 24 days per year |
| 2 | How many days per week can employees work remotely? | Up to 3 days (with manager approval) |
| 3 | Within how many days must expense claims be submitted? | 30 days |
| 4 | What is the minimum password length? | 12 characters |
| 5 | How quickly does the IT helpdesk respond? | Within 4 business hours |

Each response also lists its `sources` (file name and similarity score), which shows the answer came from Qdrant.

---

## 7. API endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/login` | No | Form fields `username` and `password`; returns a JWT |
| GET | `/health` | No | Service health (DB, LLM, Redis, Qdrant) |
| POST | `/ingest` | JWT | Queues a Celery job to index `data/docs/` |
| GET | `/ingest/{task_id}` | JWT | Status and result of an ingest job |
| POST | `/chat` | JWT | Body `{"question": "..."}`; returns `answer` and `sources` |

Example with curl:

```powershell
curl.exe -X POST http://localhost:8000/login -d "username=admin&password=<ADMIN_PASSWORD>"
curl.exe -X POST http://localhost:8000/chat -H "Authorization: Bearer <TOKEN>" -H "Content-Type: application/json" -d "{\"question\": \"What is the minimum password length?\"}"
```

---

## 8. Configuration (`.env`)

| Variable | Purpose | Example |
|---|---|---|
| `POSTGRES_USER` | Database user | `raguser` |
| `POSTGRES_PASSWORD` | Database password | `ragpass123` |
| `POSTGRES_DB` | Database name | `ragdb` |
| `JWT_SECRET` | Signs the JWT tokens. Use a long random string. | `change-this...` |
| `ADMIN_USER` | Admin created on first start | `admin` |
| `ADMIN_PASSWORD` | Admin password | `Admin@12345` |
| `GEMINI_API_KEY` | LLM key (optional) | |
| `GEMINI_MODEL` | Gemini model name | `gemini-2.5-flash` |

The service hostnames (`db`, `redis`, `qdrant`) are set in `docker-compose.yml`. `.env` is never committed.

> The admin user is created only the first time the API starts. If you change `ADMIN_PASSWORD` later, run `docker compose down -v` so it is created again.

---

## 9. Production features

- **Multi-stage Dockerfile.** The builder installs packages and pre-downloads the embedding model. The runtime image only copies the result.
- **Non-root containers.** `api` and `worker` run as `appuser`. Verify with `docker compose exec api whoami`.
- **Healthchecks.** The database, Redis and API have healthchecks, and `depends_on` waits for healthy services.
- **Persistent data.** Named volumes `pgdata` and `qdrantdata` keep data across restarts.
- **Limited exposure.** Only port 8000 is public. Qdrant is bound to `127.0.0.1:6333`, and Postgres and Redis have no published ports.
- **JSON logs.** View with `docker compose logs api --tail 20`. Each request has a `request_id` and an `X-Request-ID` response header.
- **Secure passwords.** Passwords are hashed with bcrypt. JWTs use HS256 and expire after 60 minutes.

---

## 10. Useful commands

```powershell
docker compose ps                         # service status
docker compose logs api --tail 20         # API logs (JSON)
docker compose logs worker --tail 20      # Celery worker logs
docker compose exec api whoami            # should print: appuser
docker compose exec worker whoami         # should print: appuser
docker compose restart api                # restart one service
docker compose up -d --build              # rebuild after code changes
docker compose down                       # stop (data kept)
docker compose down -v                    # stop and DELETE all data
```

---

## 11. Troubleshooting

| Problem | Cause and fix |
|---|---|
| Worker exits with `VersionMismatch ... redis-py` | `kombu` and `redis` versions clash. `requirements.txt` must pin `celery==5.4.0`, `kombu==5.4.2` and `redis==5.2.1`. Then run `docker compose up -d --build`. |
| `POST /ingest` returns 500 | Usually the same cause as above. Check `docker compose logs api --tail 40`. |
| Ingest stays `PENDING` | The worker isn't running. Run `docker compose up -d worker`. |
| Login returns 401 | Wrong password, or `.env` was changed after the first start. Use the original password, or run `docker compose down -v` and start again. |
| `/health` shows `"llm":"down"` | Missing or invalid `GEMINI_API_KEY`, or a wrong model name. Fix `.env`, run `docker compose up -d --force-recreate api`, and wait about a minute. |
| Port 8000 or 6333 already in use | Stop the other program, or change the left side of the port mapping in `docker-compose.yml`. |
| Code change has no effect | Rebuild: `docker compose up -d --build`. |
| Chat says "No documents ingested yet" | Run `POST /ingest` first and wait for `SUCCESS`. |

---

## 12. Using your own documents

1. Put `.txt` or `.md` files in `data/docs/`.
2. Rebuild, because the documents are copied into the image: `docker compose up -d --build`.
3. Log in, run `POST /ingest`, and wait for `SUCCESS`.
4. Ask questions about your documents.

---

## 13. Submission checklist

- [ ] `docker-compose.yml`
- [ ] `Dockerfile`
- [ ] Screenshot of `docker compose ps` plus the 5 working test questions (`screenshots/`)
- [ ] Optional: `whoami` output and JSON log screenshots