"""Pytest fixtures using an isolated async SQLite test database."""

import os
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Use an isolated temporary database for tests before importing app
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_nexora.db"
os.environ["DEBUG"] = "true"
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""

from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.services.seed_service import seed_system_agents  # noqa: E402

TEST_DB_URL = "sqlite+aiosqlite:///./test_nexora.db"


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    if os.path.exists("./test_nexora.db"):
        os.remove("./test_nexora.db")
    engine = create_async_engine(
        TEST_DB_URL,
        connect_args={"check_same_thread": False},
        future=True,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with session_maker() as session:
        await seed_system_agents(session)
    yield engine
    await engine.dispose()
    if os.path.exists("./test_nexora.db"):
        os.remove("./test_nexora.db")


@pytest_asyncio.fixture()
async def client(test_engine) -> AsyncGenerator[AsyncClient, None]:
    session_maker = async_sessionmaker(
        bind=test_engine, class_=AsyncSession, expire_on_commit=False
    )

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
    app.dependency_overrides.clear()
