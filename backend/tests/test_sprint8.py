import csv
from datetime import datetime, UTC
import pytest
from test_sprint3 import flow, funded
from test_sprint6 import login, send
from test_marketplace import data
from app.models import PlatformEvent as Event, User
from app.services.activity_service import record_platform_event
from app.core.config import get_settings
from app.db.seed import seed

url = "/api/admin/activity"


def event(db, name, category, uid):
    r = db.query(Event).filter_by(event_type=name).one()
    assert r.actor_user_id == uid and r.actor_email == db.get(User, uid).email
    assert r.event_category == category and r.summary.strip()
    return r


@pytest.mark.parametrize("delete", [False, True])
def test_immutable(db, delete):
    row = record_platform_event(
        db, event_category="SYSTEM", event_type="CHECK", summary="Recorded."
    )
    db.commit()
    if delete:
        db.delete(row)
    else:
        row.summary = "Edited."
    with pytest.raises(ValueError, match="append-only"):
        db.commit()
    db.rollback()
    assert db.query(Event).one().summary == "Recorded."


def test_scrub(db):
    keys = "password password_hash token jwt cookie secret otp start_otp_code pin aadhaar document_number razorpay_signature accessToken PIN".split()
    record_platform_event(
        db,
        event_category="SYSTEM",
        event_type="CHECK",
        summary="Checked.",
        metadata={"items": [dict.fromkeys(keys, "hidden")], "score": 97},
    )
    db.commit()
    db.expire_all()
    assert db.query(Event).one().metadata_json == {"items": [{}], "score": 97}


def test_identity(client, db, registered):
    event(db, "USER_REGISTERED", "AUTH", registered["id"])
    assert (
        client.post(
            "/api/auth/login",
            json=dict(email="bad@example.com", password="Wrong!123456"),
            headers={"X-Forwarded-For": "192.0.2.1, 10.0.0.1", "User-Agent": "a" * 300},
        ).status_code
        == 401
    )
    r = db.query(Event).filter_by(event_type="LOGIN_FAILED").one()
    assert (
        r.actor_user_id is None
        and r.actor_email == "bad@example.com"
        and r.ip_address == "192.0.2.1"
        and len(r.user_agent) == 255
    )
    assert "Wrong" not in str(vars(r))
    uid = login(client)
    event(db, "LOGIN_SUCCESS", "AUTH", uid)
    assert send(client).status_code == 201
    event(db, "KYC_SUBMITTED", "KYC", uid)
    event(db, "KYC_AUTO_VERIFIED", "KYC", uid)
    client.post("/api/auth/logout")
    event(db, "LOGOUT", "AUTH", uid)


@pytest.mark.parametrize("status", ["DRAFT", "OPEN"])
def test_market_events(client, db, data, status):
    owner = login(client, "organization")
    job = client.post("/api/jobs", json=dict(data, status=status)).json()
    path = "/api/jobs/" + str(job["id"])
    event(db, "JOB_CREATED", "JOB", owner)
    if status == "DRAFT":
        assert client.post(path + "/publish").status_code == 200
    event(db, "JOB_PUBLISHED", "JOB", owner)
    worker = login(client)
    assert client.post(path + "/apply").status_code == 201
    event(db, "APPLICATION_SUBMITTED", "APPLICATION", worker)
    admin = login(client, "admin")
    assert (
        client.patch(
            f"/api/admin/users/{worker}/status",
            json={"is_active": False, "reason": "Test"},
        ).status_code
        == 200
    )
    event(db, "USER_STATUS", "ADMIN", admin)


def test_execution_events(flow, db):
    call, e = flow
    funded(call, e)
    event(db, "ESCROW_FUNDED", "ESCROW", e.employer_id)
    event(db, "ESCROW_ORDER_CREATED", "ESCROW", e.employer_id)
    call("w", "verify-arrival", body=dict(otp_code=e.start_otp_code))
    assert not event(
        db, "ARRIVAL_OTP_VERIFIED", "ATTENDANCE", e.worker_id
    ).metadata_json
    call("w", "safety-report")
    event(db, "SAFETY_REPORT_FIRED", "SAFETY", e.worker_id)


def test_search_and_csv(client, db):
    uid = login(client)
    login(client, "admin")
    for prefix in "=+-@":
        record_platform_event(
            db,
            actor=db.get(User, uid),
            event_category="JOB",
            event_type="JOB_CREATED",
            summary=prefix + "SUM(1)",
            entity_type="job",
            entity_id=12345,
        )
    db.commit()
    today = datetime.now(UTC).date()
    params = dict(
        user_id=uid,
        email="WORKER@",
        q="sum",
        category="job",
        entity_type="job",
        event_type="JOB_CREATED",
        date_from=today,
        date_to=today,
    )
    page = client.get(url, params=dict(params, page=2, limit=3)).json()
    assert page["total"] == 4 and len(page["items"]) == 1
    for k, v in dict(
        email="admin",
        category="AUTH",
        user_id=9999,
        q="missing",
        date_to="2000-01-01",
        date_from="2099-01-01",
    ).items():
        assert client.get(url, params={**params, k: v}).json()["total"] == 0
    r = client.get(url + "/export.csv", params=params)
    assert r.headers["content-type"].startswith("text/csv")
    rows = list(csv.DictReader(r.text.splitlines()))
    assert len(rows) == 4 and all(row["summary"].startswith("'") for row in rows)


def test_inspect(client, db):
    seed(db, demo=True, execution=True)
    n = db.query(Event).count()
    seed(db, demo=True, execution=True)
    assert db.query(Event).count() == n > 25
    login(client, "admin")

    def get(uid):
        return client.get(f"/api/admin/users/{uid}/inspector")

    assert get(999999).status_code == 404
    for role, field in [("worker", "earned"), ("organization", "funded")]:
        uid = db.query(User).filter_by(email=role + "@empower.demo").one().id
        payload = get(uid).json()
        assert payload["account"]["id"] == uid and payload["verification_documents"]
        assert payload["worker_profile" if role == "worker" else "employer_profile"]
        assert (
            payload["escrow"][field].startswith("₹")
            and payload["escrow"][field] != "₹0.00"
        )
        assert payload["counts"]["completed_engagements"] == 2
        assert 0 < len(payload["activity"]) <= 25 and "password_hash" not in str(
            payload
        )


def test_internal(client, db, monkeypatch):
    path = "/api/internal/lifecycle-sweeps"
    monkeypatch.setattr(get_settings(), "cron_secret", None)
    monkeypatch.setattr(get_settings(), "cron_secret_key", None)
    assert client.post(path).status_code == 503
    monkeypatch.setattr(get_settings(), "cron_secret_key", "test-key")
    client.headers.pop("Origin")
    assert client.post(path, headers={"X-Cron-Secret": "wrong"}).status_code == 401
    response = client.post(path, headers={"X-Cron-Secret": "test-key"})
    assert response.status_code == 200
    row = db.query(Event).one()
    assert (
        row.actor_role_context == row.event_category == "SYSTEM"
        and row.event_type == "LIFECYCLE_SWEEP_RUN"
    )
    assert (
        row.metadata_json
        == response.json()
        == dict(expired_jobs=0, timed_out_offers=0, auto_released_engagements=0)
    )

    monkeypatch.setattr(get_settings(), "cron_secret", "native")
    assert client.get(path, headers={"Authorization": "Bearer bad"}).status_code == 401
    result = client.get(path, headers={"Authorization": "Bearer native"})
    assert result.status_code == 200
    assert result.headers["cache-control"] == "no-store"


def test_activity_rolls_back(db):
    record_platform_event(
        db, event_category="SYSTEM", event_type="CHECK", summary="Attempted."
    )
    db.flush()
    db.rollback()
    assert db.query(Event).count() == 0
