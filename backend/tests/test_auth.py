from datetime import datetime, timedelta, timezone
import pytest
from jose import jwt
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import COOKIE_NAME
from app.models import User


def test_register_hash_and_onboarding_status(client, registered, db):
    assert registered["worker_profile"] is None
    assert registered["employer_profile"] is None
    assert not registered["is_admin"]
    assert "password_hash" not in registered
    user = db.scalar(select(User).where(User.email == registered["email"]))
    assert user.password_hash.startswith("$argon2id$")
    assert client.get("/api/auth/me").json() == registered


def test_cookie_login_logout_invalidates_all_sessions(client, registered, db):
    previous = client.cookies[COOKIE_NAME]
    response = client.post("/api/auth/login", json={"email": "NEW@example.com", "password": "GoodPassword!42"})
    assert response.status_code == 200
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie
    current = client.cookies[COOKIE_NAME]
    assert client.post("/api/auth/logout").status_code == 204
    assert COOKIE_NAME not in client.cookies
    assert db.get(User, registered["id"]).token_version == 1
    assert client.get("/api/auth/me").status_code == 401
    for token in [previous, current]:
        client.cookies.set(COOKIE_NAME, token)
        assert client.get("/api/auth/me").status_code == 401
    client.cookies.clear()
    assert client.post("/api/auth/login", json={"email": "new@example.com", "password": "GoodPassword!42"}).status_code == 200
    assert client.get("/api/auth/me").status_code == 200


@pytest.mark.parametrize("field,value", [("email", "NEW@example.com"), ("phone", "+919876543210")])
def test_duplicate_registration(client, registered, field, value):
    data = {"email": "other@example.com", "phone": "+919876543211", "password": "GoodPassword!42"}
    data[field] = value
    assert client.post("/api/auth/register", json=data).status_code == 409


@pytest.mark.parametrize("extra", [{"is_admin": True}, {"token_version": 100}, {"role": "ADMIN"}])
def test_registration_cannot_assign_privileges(client, extra):
    assert client.post("/api/auth/register", json={
        "email": "bad@example.com", "phone": "+919876543212", "password": "GoodPassword!42", **extra,
    }).status_code == 422


def test_bad_password_and_disabled_account(client, registered, db):
    assert client.post("/api/auth/login", json={"email": "new@example.com", "password": "incorrect"}).status_code == 401
    user = db.get(User, registered["id"])
    user.is_active = False
    db.commit()
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json={"email": "new@example.com", "password": "GoodPassword!42"}).status_code == 401


def test_expired_token(client, registered):
    settings = get_settings()
    token = jwt.encode({"sub": str(registered["id"]), "ver": 0,
                        "exp": datetime.now(timezone.utc) - timedelta(seconds=5)},
                       settings.jwt_secret_key.get_secret_value(), algorithm="HS256")
    client.cookies.clear()
    client.cookies.set(COOKIE_NAME, token)
    assert client.get("/api/auth/me").status_code == 401


def test_invalid_and_absent_cookie(client):
    assert client.get("/api/auth/me").status_code == 401
    client.cookies.set(COOKIE_NAME, "invalid-session")
    assert client.get("/api/auth/me").status_code == 401


@pytest.mark.parametrize("origin", ["https://untrusted.example", "null", ""])
def test_csrf_untrusted_and_missing_origins(client, origin):
    response = client.post("/api/auth/login", headers={"Origin": origin},
                           json={"email": "worker@empower.demo", "password": "EmpowerDemo!2026"})
    assert response.status_code == 403


def test_csrf_referer_fallback(client):
    client.headers.pop("Origin")
    response = client.post("/api/auth/login", headers={"Referer": "http://localhost:5173/login"},
                           json={"email": "worker@empower.demo", "password": "EmpowerDemo!2026"})
    assert response.status_code == 200


def test_production_secure_cookie(client, registered, monkeypatch):
    monkeypatch.setattr(get_settings(), "environment", "production")
    response = client.post("/api/auth/login", json={"email": "new@example.com", "password": "GoodPassword!42"})
    assert "; secure" in response.headers["set-cookie"].lower()


def test_login_rate_limit(client):
    results = [client.post("/api/auth/login", json={"email": "absent@example.com", "password": "wrong"}).status_code for _ in range(11)]
    assert results[:10] == [401] * 10
    assert results[10] == 429
