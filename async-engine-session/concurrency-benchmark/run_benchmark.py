import asyncio
import subprocess
import sys
import time

import httpx

BASE = "http://127.0.0.1:8000"
N = 100


def start_server():
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "server:app", "--port", "8000", "--log-level", "error"]
    )
    for _ in range(50):
        try:
            if httpx.get(f"{BASE}/health", timeout=1).status_code == 200:
                return proc
        except Exception:
            time.sleep(0.2)
    proc.terminate()
    raise RuntimeError("Server did not start")


async def benchmark(path: str):
    limits = httpx.Limits(max_connections=200)
    async with httpx.AsyncClient(base_url=BASE, timeout=120, limits=limits) as client:
        await client.get("/health")  # warm-up connection
        start = time.perf_counter()
        responses = await asyncio.gather(*[client.get(path) for _ in range(N)])
        total = time.perf_counter() - start
    assert all(r.status_code == 200 for r in responses)
    return total


async def main():
    sync_time = await benchmark("/sync-db")
    async_time = await benchmark("/async-db")

    print(f"Sync:  {N} requests in {sync_time:.0f} s")
    print(f"Async: {N} requests in {async_time:.1f} s")

    # Extra metrics (requests per second)
    print(f"\nSync  RPS: {N / sync_time:.1f}")
    print(f"Async RPS: {N / async_time:.1f}")


if __name__ == "__main__":
    server = start_server()
    try:
        asyncio.run(main())
    finally:
        server.terminate()