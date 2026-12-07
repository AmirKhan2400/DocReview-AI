from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)
from sqlalchemy.orm import DeclarativeBase

from docreview_ai.config import settings


# Parent class for all database models
class Base(DeclarativeBase):
    pass


# Database connection engine
engine = create_async_engine(
    settings.database_url,
    echo=False,
    pool_pre_ping=True,
)


# Factory for creating database sessions
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# FastAPI database dependency
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
