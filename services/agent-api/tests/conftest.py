import os
import sys
import tempfile
from pathlib import Path

# Isolated test DB, set before app imports read settings
_tmp = tempfile.mkdtemp(prefix="agentdesk-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ.pop("OPENAI_API_KEY", None)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from app.db import SessionLocal, init_db
from app.main import app
from app.seed import seed_all


@pytest.fixture(scope="session")
def client():
    init_db()
    db = SessionLocal()
    seed_all(db)
    db.close()
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def auth_headers(client):
    r = client.post("/api/auth/login",
                    json={"email": "admin@agentdesk.ai", "password": "demo1234"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
