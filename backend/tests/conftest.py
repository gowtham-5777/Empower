import os
import shutil
from pathlib import Path

os.environ["ALLOW_PORTFOLIO_DEMO_SEED"] = "false"
os.environ["DEMO_PASSWORD"] = "EmpowerDemo!2026"
os.environ["ENVIRONMENT"] = "test"
os.environ["JWT_SECRET_KEY"] = "tests-only-secret-key-with-more-than-32-characters"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["DIRECT_DATABASE_URL"] = ""
os.environ["FRONTEND_URL"] = "http://localhost:5173"

import pytest
from alembic import command
from alembic.config import Config
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import require_admin, require_employer_profile, require_org_employer, require_worker_profile
from app.core.rate_limit import limiter
from app.db.seed import seed
from app.db.session import get_db, make_engine
from app.main import app


def guard_route(guard):
    def endpoint(value=Depends(guard)):
        return {"allowed": True}
    return endpoint


for name, guard in [
    ("worker", require_worker_profile), ("employer", require_employer_profile),
    ("organization", require_org_employer), ("admin", require_admin),
]:
    app.add_api_route("/test/guards/" + name, guard_route(guard))


@pytest.fixture(scope="session")
def seeded_database(tmp_path_factory):
    path = tmp_path_factory.mktemp("seed") / "seed.db"
    settings = get_settings()
    # Empty environment variables are ignored by Settings. Never inherit a live DSN.
    settings.direct_database_url = None
    previous = settings.database_url
    settings.database_url = "sqlite:///" + path.as_posix()
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    engine = make_engine(settings.database_url)
    with Session(engine) as db:
        seed(db, demo=True, operations=False)
    engine.dispose()
    settings.database_url = previous
    return path


@pytest.fixture
def db(seeded_database, tmp_path):
    path = tmp_path / "test.db"
    shutil.copyfile(seeded_database, path)
    engine = make_engine("sqlite:///" + path.as_posix())
    with Session(engine, expire_on_commit=False) as session:
        yield session
    engine.dispose()


@pytest.fixture
def client(db, tmp_path):
    get_settings().upload_dir = tmp_path / "uploads"
    app.dependency_overrides[get_db] = lambda: db
    limiter.reset()
    with TestClient(app, headers={"Origin": "http://localhost:5173"}) as instance:
        yield instance
    app.dependency_overrides.clear()


@pytest.fixture
def registered(client):
    response = client.post("/api/auth/register", json={
        "email": "new@example.com", "phone": "+919876543210", "password": "GoodPassword!42",
    })
    assert response.status_code == 201, response.text
    return response.json()

