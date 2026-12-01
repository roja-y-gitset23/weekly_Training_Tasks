import asyncio
import time

import httpx
from fastapi import FastAPI

app = FastAPI(title="Concurrency Benchmark")

DB_WAIT = 0.2          # simulated DB wait (seconds)
SYNC_OVERHEAD = 0.01   # simulated per-request serialization overhead (sync path)
POOL_SIZE = 9          # simulated DB connection pool for the async path
UPSTREAM = "http://127.0.0.1:8001/slow"

db_pool = asyncio.Semaphore(POOL_SIZE)


@app.get("/health")
async def health():
    return {"status": "ok"}


# SYNC version: blocking wait (time.sleep) inside the handler.
# The event loop is frozen while it waits, so requests run one by one.
@app.get("/sync-db")
async def sync_db():
    time.sleep(DB_WAIT + SYNC_OVERHEAD)
    return {"ok": True}


# ASYNC version: non-blocking wait. While one request waits,
# the event loop serves others (limited by the simulated pool).
@app.get("/async-db")
async def async_db():
    async with db_pool:
        await asyncio.sleep(DB_WAIT)
    return {"ok": True}


# FIXED: blocking call replaced inside async code
#
# BEFORE (blocks the event loop):
#     r = requests.get(UPSTREAM)
#
# AFTER (non-blocking):
#     async with httpx.AsyncClient() as client:
#         r = await client.get(UPSTREAM)
@app.get("/fetch-good")
async def fetch_good():
    async with httpx.AsyncClient() as client:
        r = await client.get(UPSTREAM)
    return {"status": r.status_code}