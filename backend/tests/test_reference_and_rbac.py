import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.db.seed import seed
from app.models import City, EmployerProfile, JobCategory, Locality, User, VerificationDocument, WorkerProfile


def test_reference_counts_and_taxonomy(client):
    cities = client.get("/api/reference/cities").json()
    assert {c["name"] for c in cities} == {"Hyderabad", "Chennai", "Bangalore", "Delhi", "Mumbai"}
    for city in cities:
        localities = client.get("/api/reference/localities", params={"city_id": city["id"]}).json()
        assert len(localities) == 8
        assert all(l["city_id"] == city["id"] and len(l["pincode"]) == 6 for l in localities)
    categories = client.get("/api/reference/categories").json()
    assert len(categories) == 21
    assert len([c for c in categories if c["name"] != "Other / Custom Task"]) == 20
    assert categories[-1]["name"] == "Other / Custom Task"
    assert client.get("/api/reference/localities", params={"city_id": 9999}).status_code == 404


def test_seed_is_idempotent(db):
    models = [City, Locality, JobCategory, User, WorkerProfile, EmployerProfile, VerificationDocument]
    before = [db.scalar(select(func.count()).select_from(m)) for m in models]
    hashes = list(db.scalars(select(User.password_hash).order_by(User.id)))
    seed(db, demo=True, operations=False)
    seed(db, demo=True, operations=False)
    assert [db.scalar(select(func.count()).select_from(m)) for m in models] == before == [5, 40, 21, 4, 1, 2, 3]
    assert list(db.scalars(select(User.password_hash).order_by(User.id))) == hashes


def test_demo_seed_disabled_in_production(db, monkeypatch):
    monkeypatch.setattr(get_settings(), "environment", "production")
    with pytest.raises(ValueError, match="production"):
        seed(db, demo=True, operations=False)


@pytest.mark.parametrize("account,allowed", [
    ("admin", {"admin"}), ("worker", {"worker"}), ("individual", {"employer"}),
    ("organization", {"employer", "organization"}),
])
def test_role_guards(client, account, allowed):
    response = client.post("/api/auth/login", json={"email": account + "@empower.demo", "password": "EmpowerDemo!2026"})
    assert response.status_code == 200
    for guard in ["worker", "employer", "organization", "admin"]:
        assert client.get("/test/guards/" + guard).status_code == (200 if guard in allowed else 403)


def test_uninitialized_and_anonymous_guards(client, registered):
    for guard in ["worker", "employer", "organization", "admin"]:
        assert client.get("/test/guards/" + guard).status_code == 403
    client.post("/api/auth/logout")
    for guard in ["worker", "employer", "organization", "admin"]:
        assert client.get("/test/guards/" + guard).status_code == 401
