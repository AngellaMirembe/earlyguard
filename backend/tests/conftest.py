import os
import sys
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO_DIR = os.path.abspath(os.path.join(BACKEND_DIR, ".."))
for p in (BACKEND_DIR, REPO_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.core.database import Base, get_db
from app.core.security import rate_limiter
from app.main import app
from app.services.seed_service import seed_database

ACCOUNT_PASSWORDS = {
    "community@earlyguard": "community123",
    "rider@earlyguard": "rider123",
    "responder@earlyguard": "responder123",
    "hospital@earlyguard": "hospital123",
    "police@earlyguard": "police123",
    "district@earlyguard": "district123",
    "admin@earlyguard": "admin123",
}


@pytest.fixture(scope="function")
def db_session(tmp_path):
    db_file = tmp_path / "test_earlyguard.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    seed_database(session)
    yield session
    session.close()
    engine.dispose()


@pytest.fixture(scope="function")
def client(db_session):
    rate_limiter.reset()

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def login_as(client: TestClient, identifier: str, password: str | None = None) -> dict:
    pwd = password or ACCOUNT_PASSWORDS.get(identifier, "admin123")
    r = client.post("/api/v1/auth/login", json={"identifier": identifier, "password": pwd})
    assert r.status_code == 200, f"Login failed for {identifier}: {r.text}"
    return r.json()


def auth_headers(client: TestClient, identifier: str) -> dict:
    tok = login_as(client, identifier)["access_token"]
    return {"Authorization": f"Bearer {tok}"}
