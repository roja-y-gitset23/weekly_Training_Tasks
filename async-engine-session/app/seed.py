import asyncio
from sqlalchemy import select, func
from app.database import engine, AsyncSessionLocal
from app.models import Base, Document


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        count = (await session.execute(select(func.count(Document.id)))).scalar_one()
        if count == 0:
            session.add_all([
                Document(title="Doc 1", content="First document"),
                Document(title="Doc 2", content="Second document"),
                Document(title="Doc 3", content="Third document"),
            ])
            await session.commit()


if __name__ == "__main__":
    asyncio.run(seed())
    print("Seeded 3 documents")