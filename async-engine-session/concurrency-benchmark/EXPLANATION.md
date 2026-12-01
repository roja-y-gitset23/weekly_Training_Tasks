# Why blocking calls inside async def are dangerous

An async server runs on ONE event loop thread. Every `async def` handler shares
that thread and takes turns by pausing at `await`.

A blocking call (`time.sleep`, `requests.get`, a sync DB driver) never yields
control back to the loop. While it waits, the whole server is frozen: other
requests, health checks and timeouts all queue behind it.

In the benchmark, 100 requests with a 0.2 s blocking wait ran one at a time
(~21 s). With `await asyncio.sleep(0.2)` the loop served other requests during
each wait (~2.4 s).

One slow blocking call can make an entire async service look "down" under load.

Fix: use async libraries (httpx.AsyncClient, asyncpg) with `await`, or use a
plain `def` endpoint (FastAPI runs it in a threadpool) for unavoidable blocking code.