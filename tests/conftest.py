import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["DATABASE_URL"] = f"sqlite:///{ROOT / 'test_noc.db'}"
os.environ["SECRET_KEY"] = "test-secret-key-at-least-32-bytes-long!!"

from fastapi.testclient import TestClient

from app import seed
from app.db import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    seed.run()
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _token(client, user):
    r = client.post("/api/v1/token", data={"username": user, "password": "dev-password"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def engineer(client):
    return _token(client, "engineer1")


@pytest.fixture
def engineer2(client):
    return _token(client, "engineer2")


@pytest.fixture
def agent(client):
    return _token(client, "noc-agent")
