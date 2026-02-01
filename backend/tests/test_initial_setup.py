import pytest
from httpx import AsyncClient
from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy.pool import StaticPool
from app.main import app
from app.core.db import get_session
from app.models.user import User

# Use in-memory SQLite for tests
DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False}, 
    poolclass=StaticPool
)

@pytest.fixture(name="session")
def session_fixture():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    SQLModel.metadata.drop_all(engine)

def test_create_user(session: Session):
    user = User(email="test@example.com", hashed_password="hashed_secret")
    session.add(user)
    session.commit()
    session.refresh(user)
    
    assert user.id is not None
    assert user.email == "test@example.com"
