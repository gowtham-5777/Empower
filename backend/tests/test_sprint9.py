from collections import Counter
from datetime import date
from secrets import token_hex

import pytest
from app.core.config import get_settings
from app.core.security import COOKIE_NAME, hash_password, verify_password
from app.db.seed import seed
from app.models import User, Job, PlatformEvent, City, Locality, JobCategory
from test_sprint6 import login


def test_showcase_production(db, monkeypatch):
    monkeypatch.setattr(get_settings(), "environment", "production")
    seed(db, showcase=True)
    seed(db, showcase=True)
    with pytest.raises(ValueError):
        seed(db, demo=True, showcase=True)
    samples = db.query(Job).filter_by(is_sample_listing=True).all()
    assert sorted(Counter(j.city_id for j in samples).values()) == [3] * 5
    assert len({j.employer_id for j in samples}) == 1
    assert all(j.status == "OPEN" and j.start_date > date.today() for j in samples)
    assert [db.query(m).count() for m in (City, Locality, JobCategory)] == [5, 40, 21]
    assert db.query(Job).filter_by(is_sample_listing=False).count() == 18


def test_locked_publisher(db, client):
    seed(db, showcase=True)
    u = db.query(User).filter_by(email="pilot-showcase@empower.internal").one()
    assert not u.is_active and not u.is_admin
    assert u.employer_profile.verification_status == "VERIFIED"
    password = token_hex(15)
    u.password_hash = hash_password(password)
    db.commit()
    r = client.post("/api/auth/login", json=dict(email=u.email, password=password))
    assert r.status_code == 401 and not r.cookies


def test_sample_guidance(db, client):
    seed(db, showcase=True)
    assert client.get("/api/public/overview").json()["sample_jobs"] == 15
    sample = client.get("/api/jobs?q=Nursery").json()["items"][0]
    assert sample["is_sample_listing"]
    path = f"/api/jobs/{sample['id']}"
    assert client.get(path).json()["is_sample_listing"]
    login(client)
    result = client.post(path + "/apply")
    assert (
        result.status_code == 400
        and result.json()["detail"]
        == "This is a curated pilot showcase listing. Switch to Employer mode to post a live job and test the full hiring & escrow workflow."
    )


def test_password_rotation(db, client, registered):
    path = "/api/auth/change-password"
    old = client.cookies[COOKIE_NAME]
    current = "GoodPassword!42"
    new = "Az9" + token_hex(14)
    r = client.post(path, json=dict(current_password=current, new_password=new))
    assert r.status_code == 204 and "HttpOnly" in r.headers["set-cookie"]
    db.expire_all()
    user = db.get(User, registered["id"])
    assert user.token_version == 1 and verify_password(new, user.password_hash)
    event = db.query(PlatformEvent).filter_by(event_type="PASSWORD_CHANGED").one()
    assert event.actor_user_id == user.id
    assert all(s not in str(vars(event)) for s in (current, new, user.password_hash))
    assert client.get("/api/auth/me").status_code == 200
    client.cookies.clear()
    client.cookies.set(COOKIE_NAME, old)
    assert client.get("/api/auth/me").status_code == 401


@pytest.mark.parametrize(
    "current,new,status",
    [
        ("wrong", "DifferentPass42", 400),
        ("GoodPassword!42", "GoodPassword!42", 400),
        ("GoodPassword!42", "short", 422),
        ("GoodPassword!42", "onlyletters", 400),
    ],
)
def test_password_rejection(client, registered, current, new, status):
    r = client.post(
        "/api/auth/change-password",
        json=dict(current_password=current, new_password=new),
    )
    assert r.status_code == status and current not in r.text and new not in r.text
    assert client.get("/api/auth/me").status_code == 200
