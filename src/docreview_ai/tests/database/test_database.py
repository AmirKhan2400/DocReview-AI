import pytest
from sqlalchemy import text

from docreview_ai.database.database import engine


@pytest.mark.asyncio
async def test_database_connection():
    try:
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT 1"))
    finally:
        await engine.dispose()

    assert result.scalar_one() == 1
