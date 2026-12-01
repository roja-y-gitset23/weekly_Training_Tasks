import asyncio
import subprocess
import sys
import time

import httpx

N = 20


def start(module, port):
    return subprocess.Popen(
        [sys.executable, "-m", "uvicorn", module, "--port", str(port), "--log-level", "error"]
    )


async def hit(path):
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=60) as c:
        await c.get("/health")
        t = time.perf_counter()
        await asyncio.gather(*[c.get(path) for _ in range(N)])
        return time.perf_counter() - t


async def main():
    bad = await hit("/fetch-bad")
    good = await hit("/fetch-good")
    print(f"BEFORE (requests.get inside async def): {N} requests in {bad:.1f} s")
    print(f"AFTER  (httpx.AsyncClient + await):     {N} requests in {good:.1f} s")


if __name__ == "__main__":
    procs = [start("upstream:app", 8001), start("server:app", 8000)]
    time.sleep(3)
    try:
        asyncio.run(main())
    finally:
        for p in procs:
            p.terminate()