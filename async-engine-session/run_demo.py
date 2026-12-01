import asyncio
import httpx

from app.database import engine, print_pool_settings
from app.main import app
from app.seed import seed


async def main():
    await seed()  # create table + insert 3 rows (silent, skipped if they exist)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/documents")
        print(f"GET /documents -> {r.status_code} (async)")

    print_pool_settings()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())