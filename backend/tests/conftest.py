import pytest
import pytest_asyncio
import tempfile
import shutil
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from app.main import app
from app.core.db import get_session
from app.core.config import settings
from app.models import *
# Override settings for test removed - not working due to import order.
# Using localhost in base_url works because it is allowed by default.

# Use an in-memory SQLite database for testing
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=None,
    echo=False,
)

TestingSessionLocal = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

async def override_get_session():
    async with TestingSessionLocal() as session:
        yield session

app.dependency_overrides[get_session] = override_get_session

# Use a temp directory for vault storage during tests
_original_storage_path = settings.NOOK_STORAGE_PATH

@pytest.fixture(autouse=True)
def _temp_vault(tmp_path):
    """Override the vault storage path to a temp dir per test."""
    settings.NOOK_STORAGE_PATH = str(tmp_path / "vault")
    yield
    settings.NOOK_STORAGE_PATH = _original_storage_path

@pytest_asyncio.fixture(scope="function")
async def session():
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    async with TestingSessionLocal() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)

@pytest_asyncio.fixture(scope="function")
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://localhost"
    ) as ac:
        yield ac
