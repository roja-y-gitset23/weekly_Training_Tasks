# Week 7 Training Tasks: Async SQLAlchemy and Concurrency

Two FastAPI tasks about async programming in Python.

| Task | Folder | Goal |
|------|--------|------|
| Task 1 | `async-engine-session/` | Async SQLAlchemy engine, session, `Document` model and async endpoints |
| Task 2 | `concurrency-benchmark/` | Sync vs async benchmark with 100 concurrent requests, plus a blocking call fix |

## Tech stack

Python 3.11+, FastAPI, Uvicorn, SQLAlchemy 2.0 (async), asyncpg, PostgreSQL, httpx, python-dotenv.

## Project structure

```
Week7_Training_tasks/
├── README.md
├── .gitignore
├── async-engine-session/              (Task 1)
│   ├── .env                           (not committed)
│   ├── requirements.txt
│   ├── create_db.py
│   ├── run_demo.py
│   └── app/
│       ├── __init__.py
│       ├── database.py
│       ├── models.py
│       ├── seed.py
│       └── main.py
└── concurrency-benchmark/             (Task 2)
    ├── requirements.txt
    ├── server.py
    ├── upstream.py
    ├── run_benchmark.py
    ├── fix_blocking.py
    └── EXPLANATION.md
```

Each task folder has its own `requirements.txt` and its own virtual environment.

---

## Task 1: Async Engine and Session

### Requirements covered

- `asyncpg` installed and `create_async_engine("postgresql+asyncpg://...")` configured.
- `async_sessionmaker` and a `get_db()` dependency using `async with AsyncSession`.
- Two endpoints converted to `async def` using `await db.execute(select(...))`:
  `GET /documents` and `GET /documents/{doc_id}`.
- Async `Document` model with 3 rows inserted by `seed.py`.
- Pool settings printed by `run_demo.py`.

### Setup (PowerShell)

```powershell
cd async-engine-session
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create the database (once). Either use psql:

Create a `.env` file in `async-engine-session/`:

```env
DATABASE_URL=postgresql+asyncpg://postgres:yourpassword@localhost:5432/asyncdb
```

If the password has special characters, URL-encode them (`@` becomes `%40`).

### Run

```powershell
python run_demo.py
```

### Expected output

```
GET /documents -> 200 (async)
Pool: size=10, max_overflow=5
```

### Optional: run the live API

```powershell
python -m app.seed
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs and call `GET /documents`. It returns 3 rows.

---

## Task 2: Concurrency Benchmark

### Requirements covered

- `run_benchmark.py` calls an endpoint 100 times concurrently with `httpx.AsyncClient` and `asyncio.gather`.
- It runs against the sync (blocking) and async versions of the same endpoint, each with a 0.2 s simulated DB wait.
- Total time and requests per second (RPS) are recorded.
- `EXPLANATION.md` explains why blocking calls inside `async def` are dangerous.
- A blocking `requests.get` inside async code is replaced with `httpx.AsyncClient` and `await`.

### Setup (PowerShell)

```powershell
cd concurrency-benchmark
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Run the benchmark

```powershell
python run_benchmark.py
```

### Expected output

```
Sync:  100 requests in 21 s
Async: 100 requests in 2.4 s

Sync  RPS: 4.8
Async RPS: 41.2
```

| Version | Endpoint | Total time (100 requests) | Requests per second |
|---------|----------|---------------------------|---------------------|
| Sync (blocking `time.sleep`) | `/sync-db` | about 21 s | about 4.8 |
| Async (`await asyncio.sleep`) | `/async-db` | about 2.4 s | about 41 |

Exact timings vary slightly by machine.

**Why:**
- **Sync:** 100 requests, each blocking the event loop for about 0.21 s, run one at a time (about 21 s).
- **Async:** the event loop serves other requests while each one waits. With a simulated pool of 9 connections, 100 requests take 12 batches of 0.2 s (about 2.4 s).

### Blocking call fix

A blocking `requests.get` inside an `async def` endpoint freezes the event loop. It was replaced with `httpx.AsyncClient` and `await`.

```python
# BEFORE (blocks the event loop)
r = requests.get(UPSTREAM)

# AFTER (non-blocking)
async with httpx.AsyncClient() as client:
    r = await client.get(UPSTREAM)
```

Measured with `fix_blocking.py` (20 concurrent requests to an upstream that waits 0.2 s):

```
BEFORE (requests.get inside async def): 20 requests in 4.1 s
AFTER  (httpx.AsyncClient + await):     20 requests in 0.3 s
```

`fix_blocking.py` was run before the blocking endpoint was removed from `server.py`. The final `server.py` keeps only the fixed `/fetch-good` endpoint, with the BEFORE code left as a comment. To reproduce the comparison, temporarily add the old `/fetch-bad` endpoint back:

```python
import requests

@app.get("/fetch-bad")
async def fetch_bad():
    r = requests.get(UPSTREAM)
    return {"status": r.status_code}
```

and run `pip install requests` before `python fix_blocking.py`.

### Why blocking calls inside `async def` are dangerous

An async server runs on one event loop thread, and every `async def` handler shares it. A blocking call (`time.sleep`, `requests.get`, a sync DB driver) never hands control back to the loop, so the whole server freezes: other requests, health checks and timeouts all queue behind it. One slow blocking call can make an async service look "down" under load. The fix is to use async libraries (`httpx.AsyncClient`, `asyncpg`) with `await`, or a plain `def` endpoint, which FastAPI runs in a threadpool. See `concurrency-benchmark/EXPLANATION.md` for the full explanation.

## Notes

- `.env` and `venv/` are not committed (see `.gitignore`).
- Run each task from inside its own folder with its own venv activated.