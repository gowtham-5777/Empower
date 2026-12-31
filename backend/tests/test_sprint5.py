import pytest
from sqlalchemy import update
from sqlalchemy.exc import OperationalError

from app.core.config import Settings, get_settings
from app.db.seed import seed
from app.models import City, Job


def test_live_public_counts(client, db):
    data = client.get("/api/public/overview").json()
    assert data["active_cities"] == len(data["cities"]) == 5
    assert data["categories"] == 21 and data["completed_engagements"] == 0
    assert data["open_jobs"] == sum(c["open_jobs"] for c in data["cities"]) == 18
    for city in data["cities"]:
        assert set(city) == {"id", "name", "open_jobs", "top_categories"}
        assert 0 < len(city["top_categories"]) <= 3
        assert all(set(c) == {"name", "open_jobs"} for c in city["top_categories"])
    db.execute(update(Job).values(status="CLOSED"))
    empty = client.get("/api/public/overview").json()
    assert empty["open_jobs"] == 0 and len(empty["cities"]) == 5


def test_overview_counts_all_open_jobs_but_only_launched_cities(client, db):
    db.execute(update(City).where(City.name == "Delhi").values(is_active=False))
    response = client.get("/api/public/overview")
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["open_jobs"] == 18
    assert response.json()["active_cities"] == 4


def test_health(client, db, monkeypatch):
    assert client.get("/api/health").json() == {
        "status": "ok",
        "database": "connected",
        "environment": "test",
    }

    def offline(statement):
        assert str(statement) == "SELECT 1"
        raise OperationalError("secret", {}, Exception())

    monkeypatch.setattr(db, "execute", offline)
    response = client.get("/api/health")
    assert response.status_code == 503 and "secret" not in response.text


def test_production_rejects_demo_even_with_legacy_opt_in(client, db, monkeypatch):
    assert client.post("/api/auth/demo/admin").status_code == 200
    cfg = get_settings()
    monkeypatch.setattr(cfg, "environment", "production")
    assert client.post("/api/auth/demo/admin").status_code == 404
    assert client.get("/api/auth/session").json() is None
    monkeypatch.setattr(cfg, "allow_portfolio_demo_seed", True)
    with pytest.raises(ValueError):
        seed(db, demo=True)
    assert client.post("/api/auth/demo/admin").status_code == 404
    assert client.post("/api/auth/login", json={"email": "admin@empower.demo", "password": "EmpowerDemo!2026"}).status_code == 401
    login = client.post("/api/auth/register", json={"email": "private@example.org", "phone": "+919876543299", "password": "SyntheticOnly!2026"})
    assert login.status_code == 201 and not login.json()["is_admin"]
    cookie = login.headers["set-cookie"].lower()
    assert all(flag in cookie for flag in ("httponly", "secure", "samesite=lax"))
    assert "domain=" not in cookie


@pytest.mark.parametrize(
    "override",
    [
        {"razorpay_key_secret": "rzp_live_secret"},
        {"frontend_url": "https://*"},
        {"frontend_url": "*"},
        {"frontend_url": "http://example.org"},
        {"razorpay_key_id": "rzp_live_example"},
    ],
)
def test_invalid_production_configuration(override):
    with pytest.raises(ValueError):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql://localhost/test",
            **({"frontend_url": "https://example.org"} | override),
        )


def test_anonymous_session_and_demo_allowlist(client):
    assert client.get("/api/auth/session").json() is None
    assert client.post("/api/auth/demo/unknown").status_code == 404
    assert client.post("/api/auth/demo/worker").status_code == 200
    assert client.get("/api/auth/session").json()["worker_profile"][
        "onboarding_completed"
    ]
