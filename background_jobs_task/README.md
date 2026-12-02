# Week 7 Training Tasks: Background Jobs, Structured Logging and Health Check

This repository contains two FastAPI mini-projects:

| Task | Folder | What it shows |
|---|---|---|
| Task 1: Background Jobs | `background_jobs_task/` | FastAPI `BackgroundTasks`, a Celery job, and a Celery Beat nightly schedule |
| Task 2: Structured Logging and Health Check | `background_jobs_task/structured-logging-health/` | JSON request logs, `X-Request-ID` header, and a `/health` endpoint that returns 503 when a component fails |

## Project structure

```
background_jobs_task/
├── app/
│   ├── __init__.py
│   ├── database.py          # SQLite engine and session
│   ├── models.py            # User and Document models
│   ├── background.py        # mock welcome email (BackgroundTasks)
│   ├── celery_app.py        # Celery config and Beat schedule
│   ├── tasks.py             # reindex_tenant and reindex_all_tenants
│   └── main.py              # POST /users, POST /tenants/{id}/reindex
├── seed.py                  # 12 docs for tenant 1, 3 docs for tenant 2
├── requirements.txt
├── .env / .env.example
├── README.md
└── structured-logging-health/
    ├── app/
    │   ├── __init__.py
    │   ├── database.py      # PostgreSQL engine (pre-ping, 3 s connect timeout)
    │   ├── models.py        # User model with tenant_id
    │   ├── auth.py          # JWT create and decode
    │   ├── llm.py           # Gemini call and cached LLM health check
    │   ├── middleware.py    # request_id, JSON logs, X-Request-ID header
    │   └── main.py          # /login, /chat, /health
    ├── seed.py              # 3 users across 2 tenants
    ├── requirements.txt
    ├── .env / .env.example
    └── README.md
```

## Prerequisites

| Software | Used for |
|---|---|
| Python 3.12 or 3.13 (3.14 may work but some packages lag behind it) | running both projects |
| Docker Desktop (with WSL 2 enabled) | Redis for Task 1, PostgreSQL for Task 2 |
| Gemini API key (https://aistudio.google.com/apikey) | Task 2 only (`/chat` and the LLM health check) |

Windows notes:
- Docker Desktop needs the Virtual Machine Platform feature. Run `wsl --install` in an administrator PowerShell and restart if the installer complains.
- Celery on Windows must use `--pool=solo`.

## One-time setup

```powershell
cd C:\Week7_Training_tasks
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation, run `Set-ExecutionPolicy -Scope Process Bypass` and activate again.

---

# Task 1: Background Jobs

## Requirements covered

- `BackgroundTasks` sends a mock welcome email after `POST /users` without delaying the response.
- Celery re-indexes all documents of a tenant (heavy job).
- A Celery Beat job runs every night (02:00 IST).
- Logs show clearly when each job starts and ends.

## Setup

```powershell
cd C:\Week7_Training_tasks\background_jobs_task
pip install -r requirements.txt
docker run -d --name redis-jobs -p 6379:6379 redis:7
python seed.py
```

`requirements.txt`:

```
fastapi
uvicorn
sqlalchemy
celery>=5.5
redis>=6.1.0
python-dotenv
```

`.env`:

```
REDIS_URL=redis://localhost:6379/0
DATABASE_URL=sqlite:///./app.db
BEAT_DEMO=1
```

Set `BEAT_DEMO=1` to run the "nightly" job every 60 seconds for demonstration. Set `BEAT_DEMO=0` for the real 02:00 schedule.

If Redis was already created, use `docker start redis-jobs` instead of `docker run`.

## Run (three terminals, venv active, inside `background_jobs_task`)

| Terminal | Command |
|---|---|
| 1: API | `uvicorn app.main:app --reload` |
| 2: Worker | `celery -A app.celery_app worker --pool=solo --loglevel=info` |
| 3: Beat | `celery -A app.celery_app beat --loglevel=info` |

## Test

```powershell
curl.exe -X POST http://127.0.0.1:8000/users -H "Content-Type: application/json" -d '{\"name\":\"Asha\",\"email\":\"asha@example.com\",\"tenant_id\":1}'
curl.exe -X POST http://127.0.0.1:8000/tenants/1/reindex
```

## Expected output

API terminal:

```
POST /users -> 201 in 40 ms
[background] welcome email started to=asha@example.com
[background] welcome email sent
```

Worker terminal:

```
[celery] reindex tenant=1 started
[celery] reindex tenant=1 finished (12 s)
```

Beat triggers the nightly job and the worker prints:

```
[celery-beat] nightly job started
[celery] reindex tenant=1 started
[celery] reindex tenant=1 finished (12 s)
[celery] reindex tenant=2 started
[celery] reindex tenant=2 finished (3 s)
[celery-beat] nightly job finished
```

The "40 ms" value varies by machine. The "12 s" comes from the 12 seeded documents at 1 second each.

## When to choose BackgroundTasks and when Celery

1. Use FastAPI `BackgroundTasks` for small, quick jobs (welcome email, a log write) that can run in the same process, where losing the job on a crash is acceptable.
2. Use Celery for heavy or long jobs (re-indexing a tenant's documents), and when you need retries, a separate worker, scheduling with Beat, or job status tracking.
3. Rule of thumb: if the job can be lost on a server restart, use `BackgroundTasks`; if it must survive restarts or run on a schedule, use Celery.

---

# Task 2: Structured Logging and Health Check

## Requirements covered

- Middleware creates a `request_id` and logs JSON: `{request_id, user_id, tenant_id, method, path, status, duration_ms}`.
- `request_id` is returned in the `X-Request-ID` response header.
- `GET /health` checks the database (`SELECT 1`) and the LLM (small test call, cached for 30 seconds).
- Returns `{"status":"ok","db":"ok","llm":"ok"}`, or HTTP 503 naming the failing component.
- Stopping the database makes the health check return 503.

## Setup

```powershell
cd C:\Week7_Training_tasks\background_jobs_task\structured-logging-health
pip install -r requirements.txt
docker run -d --name pg-health -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=healthdb -p 5600:5432 postgres:16
python seed.py
```

`requirements.txt`:

```
fastapi
uvicorn
sqlalchemy
psycopg[binary]
python-dotenv
PyJWT
google-genai
```

`.env`:

```
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5600/healthdb
JWT_SECRET=replace-this-with-a-long-random-secret-key-32chars
GEMINI_API_KEY=PASTE_YOUR_GEMINI_KEY_HERE
GEMINI_MODEL=gemini-2.5-flash
```

Never commit `.env`. Commit `.env.example` with empty values instead.

If a container named `pg-health` already exists, use `docker start pg-health`. If the port is taken, choose another port in both the `docker run` command and `DATABASE_URL`.

## Run

```powershell
uvicorn app.main:app --no-access-log --reload
```

`--no-access-log` hides uvicorn's own request lines so only the JSON logs show.

## Test

Log in as user 3 (tenant 1) and call `/chat`:

```powershell
$token = (Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/login -ContentType "application/json" -Body '{"email":"carol@example.com"}').access_token

'{"message":"Say hello in one line"}' | Out-File -Encoding ascii body.json
curl.exe -i -X POST http://127.0.0.1:8000/chat -H "Authorization: Bearer $token" -H "Content-Type: application/json" --data-binary "@body.json"
```

Health check:

```powershell
curl.exe -i http://127.0.0.1:8000/health
```

Stop the database and show 503:

```powershell
docker stop pg-health
curl.exe -i http://127.0.0.1:8000/health
docker start pg-health
```

## Expected output

Server terminal (one JSON line per request):

```
{"request_id": "a1b2c3d4", "user_id": 3, "tenant_id": 1, "method": "POST", "path": "/chat", "status": 200, "duration_ms": 812}
{"request_id": "e5f6a7b8", "user_id": null, "tenant_id": null, "method": "GET", "path": "/health", "status": 200, "duration_ms": 1204}
```

Healthy `/health`:

```
HTTP/1.1 200 OK
x-request-id: e5f6a7b8
{"status":"ok","db":"ok","llm":"ok"}
```

With the database stopped:

```
HTTP/1.1 503 Service Unavailable
x-request-id: 9c0d1e2f
{"status":"error","db":"fail","llm":"ok"}
```

Notes:
- Request IDs are random 8-character values.
- `duration_ms` varies with Gemini latency. The first `/health` call is slower because of the real LLM call; later calls within 30 seconds use the cached result.
- `/chat` does not use the database, so it keeps working while the database is stopped.

---

# Troubleshooting

| Problem | Fix |
|---|---|
| `VersionMismatch: Redis transport requires redis-py 6.1.0 or later` | `pip install --upgrade "redis>=6.1.0"` |
| `KeyError: 'task_acks_on_failure'` | Celery, kombu and redis versions are out of step; run `pip install --upgrade --force-reinstall celery kombu billiard vine amqp "redis>=6.1.0"`, or use Python 3.12 or 3.13 |
| `WinError 32` on `celery.exe` during pip install | Stop all Celery processes (`taskkill /F /IM celery.exe`) and reinstall |
| Docker install: "Virtual Machine Platform not enabled" | Run `wsl --install` in an administrator PowerShell, restart, reinstall |
| `password authentication failed for user "postgres"` | A different PostgreSQL is using that port; create a fresh container on another port and update `DATABASE_URL` |
| `docker stop pg-health` says no such container | Create it with the `docker run` command above, re-seed, and restart uvicorn |
| `/chat` returns 422 in PowerShell | Quoting problem; send the body from a file with `--data-binary "@body.json"` |


