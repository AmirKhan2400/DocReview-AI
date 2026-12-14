import pytest_asyncio

from docreview_ai.database.database import AsyncSessionLocal,engine


@pytest_asyncio.fixture
async def db_session():
    async with AsyncSessionLocal() as session:
        yield session
        await session.rollback()

    await engine.dispose()