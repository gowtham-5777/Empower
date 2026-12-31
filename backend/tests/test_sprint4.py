import pytest
from app.main import app
from app.db.seed import seed
from app.models import (
    AdminAuditLog,
    Dispute,
    Engagement,
    EscrowRecord,
    LedgerEntry,
    Notification,
    User,
    VerificationDocument,
    Job,
    Application,
    Conversation,
    Message,
)

A = "/api/admin/"


def login(c, role="admin"):
    r = c.post(
        "/api/auth/login",
        json={"email": role + "@empower.demo", "password": "EmpowerDemo!2026"},
    )
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_all_routes(client):
    routes = [
        (
            method,
            path.replace("{doc_id}", "1")
            .replace("{dispute_id}", "1")
            .replace("{user_id}", "1")
            .replace("{job_id}", "1"),
        )
        for path, methods in app.openapi()["paths"].items()
        if path.startswith(A)
        for method in methods
    ]
    assert len(routes) == 11
    for code in [401, 403]:
        if code == 403:
            login(client, "worker")
        for method, url in routes:
            assert client.request(method, url).status_code == code


@pytest.fixture
def demo(db):
    seed(db, demo=True)
    return db.query(Dispute).one().id


def test_seed_and_overview(client, db, demo):
    seed(db, demo=True)
    assert [
        db.query(m).count()
        for m in (
            User,
            VerificationDocument,
            Job,
            Application,
            Engagement,
            EscrowRecord,
            LedgerEntry,
            Dispute,
            Conversation,
            Message,
        )
    ] == [4, 5, 19, 3, 1, 1, 2, 1, 1, 1]
    login(client)
    d = client.get(A + "overview").json()
    assert d["users"] == dict(
        total=4,
        active=4,
        suspended=0,
        workers_onboarded=1,
        individual_employers=1,
        organization_employers=1,
    )
    assert d["marketplace"] == dict(
        open_jobs=18,
        filled_jobs=1,
        total_applications=3,
        active_engagements=0,
        completed_engagements=0,
    )
    assert len(d["cities"]) == 5 and sum(x["jobs"] for x in d["cities"]) == 19
    assert d["trust"] == dict(open_disputes=1, pending_verifications=2)
    assert float(d["escrow"]["held"]) == 1001


def test_review(client, db, demo):
    uid = login(client)
    for role, decision, status in [
        ("WORKER", "REJECT", "REJECTED"),
        ("EMPLOYER", "APPROVE", "VERIFIED"),
    ]:
        doc = client.get(
            A + "verifications?status=PENDING&profile_type=" + role
        ).json()["items"][0]
        path = A + f"verifications/{doc['id']}/review"
        assert (
            client.post(
                path, json=dict(decision="REJECT", reviewer_notes=" ")
            ).status_code
            == 422
        )
        data = dict(decision=decision, reviewer_notes="Document expiry checked")
        assert client.post(path, json=data).status_code == 200
        assert client.post(path, json=data).status_code == 409
        assert db.get(VerificationDocument, doc["id"]).reviewed_by == uid
        assert (
            getattr(
                db.get(User, doc["user_id"]), role.lower() + "_profile"
            ).verification_status
            == status
        )
        assert (
            db.query(Notification).filter_by(user_id=doc["user_id"]).one().body
            == data["reviewer_notes"]
        )
    assert db.query(AdminAuditLog).count() == 2


def test_response(client, db, demo):
    path = f"/api/disputes/{demo}/respond"
    login(client, "individual")
    assert client.post(path, json={"statement": "test"}).status_code == 403
    login(client, "worker")
    assert client.post(path, json={}).status_code == 422
    for text in ["First", "Second"]:
        assert client.post(path, json={"statement": text}).status_code == 200
    login(client, "organization")
    assert (
        client.post(
            path, json={"evidence_urls": ["https://example.org/proof"]}
        ).status_code
        == 200
    )
    assert db.query(Notification).count() == 3
    login(client)
    d = client.get(A + "disputes?status=OPEN").json()["items"][0]
    assert d["counter_statement"] == "First\n\nSecond" and len(d["evidence_urls"]) == 2
    assert len(d["messages"]) == 1 and len(d["escrow"]["ledger_entries"]) == 2


@pytest.mark.parametrize(
    "mode,pct,amounts",
    [
        ("FULL_RELEASE", 100, ("950.95", "0.00", "50.05")),
        ("PARTIAL_SPLIT", 33, ("313.81", "670.67", "16.52")),
        ("FULL_REFUND", 0, ("0.00", "1001.00", "0.00")),
    ],
)
def test_resolve(client, db, demo, mode, pct, amounts):
    login(client)
    url = A + f"disputes/{demo}/resolve"
    data = dict(
        resolution_type=mode,
        worker_payout_pct=pct,
        admin_notes="Trip sheets and dispatch logs reviewed.",
    )
    assert client.post(url, json=dict(data, admin_notes=" ")).status_code == 422
    result = client.post(url, json=data).json()
    assert (
        tuple(result[k] for k in ("worker_amount", "employer_refund", "fee_amount"))
        == amounts
    )
    assert client.post(url, json=data).status_code == 409
    entries = db.query(LedgerEntry).all()
    assert len({x.idempotency_key for x in entries}) == len(entries)
    for event in ("Funding", "Resolution"):
        assert [
            sum(x.amount for x in entries if x.entry_type == t and x.note == event)
            for t in ("DEBIT", "CREDIT")
        ] == [1001, 1001]
    d = client.get(A + f"disputes/{demo}").json()
    assert d["status"] == "RESOLVED" and d["resolution_type"] == mode
    assert d["engagement"]["status"] == ("COMPLETED" if pct else "CANCELLED")
    assert d["escrow"]["status"] == ("RELEASED" if pct else "REFUNDED")
    assert db.query(AdminAuditLog).one().metadata_json["worker_amount"] == amounts[0]
    assert db.query(Notification).count() == 2
    assert float(client.get(A + "overview").json()["escrow"]["held"]) == 0
    login(client, "worker")
    assert (
        client.post(
            f"/api/disputes/{demo}/respond", json={"statement": "late"}
        ).status_code
        == 409
    )


def test_suspend(client, db):
    worker = login(client, "worker")
    cookies = dict(client.cookies)
    admin = login(client)

    def change(uid, active):
        return client.patch(
            A + f"users/{uid}/status",
            json=dict(is_active=active, reason="Account review"),
        )

    assert change(admin, False).status_code == 400
    assert change(worker, False).status_code == 200
    assert db.get(User, worker).token_version == 1
    assert client.get(A + "users?q=worker&status=suspended").json()["total"] == 1
    assert change(worker, True).status_code == 200
    client.cookies.clear()
    client.cookies.update(cookies)
    assert client.get("/api/auth/me").status_code == 401
    assert db.query(AdminAuditLog).count() == 2


def test_jobs(client, db):
    login(client)
    j = client.get(A + "jobs?q=driver&status=OPEN&limit=1").json()["items"][0]
    url = A + f"jobs/{j['id']}/moderate"
    for action, status in [("CLOSE", "CLOSED"), ("CANCEL", "CANCELLED")]:
        assert (
            client.patch(url, json=dict(action=action, reason=" ")).status_code == 422
        )
        assert (
            client.patch(
                url, json=dict(action=action, reason="Policy violation")
            ).json()["status"]
            == status
        )
    logs = client.get(A + "audit-logs?action=JOB_MODERATED&target_type=job").json()
    assert (
        logs["total"] == 2 and logs["items"][0]["admin_email"] == "admin@empower.demo"
    )
    assert db.query(Notification).filter_by(user_id=j["employer_id"]).count() == 2


def test_audit_append_only(client, db):
    login(client)
    job = db.query(Job).first()
    url = A + f"jobs/{job.id}/moderate"
    assert (
        client.patch(
            url, json=dict(action="CLOSE", reason="Duplicate listing")
        ).status_code
        == 200
    )
    row = db.query(AdminAuditLog).one()
    row.action_type = "changed"
    with pytest.raises(ValueError, match="append-only"):
        db.flush()
    db.rollback()
    db.delete(row)
    with pytest.raises(ValueError, match="append-only"):
        db.flush()
    db.rollback()
    assert db.query(AdminAuditLog).one().action_type == "JOB_MODERATED"


def test_settlement_rolls_back_if_audit_fails(client, db, demo):
    from sqlalchemy import event

    login(client)

    def fail(*args):
        raise RuntimeError("audit unavailable")

    event.listen(AdminAuditLog, "before_insert", fail)
    try:
        with pytest.raises(RuntimeError, match="audit unavailable"):
            client.post(
                A + f"disputes/{demo}/resolve",
                json={
                    "resolution_type": "FULL_RELEASE",
                    "admin_notes": "Verified dispatch documents.",
                },
            )
    finally:
        event.remove(AdminAuditLog, "before_insert", fail)
        db.rollback()
    assert db.query(Dispute).one().status == "OPEN"
    assert db.query(EscrowRecord).one().status == "DISPUTED"
    assert db.query(Engagement).one().status == "DISPUTED"
    assert db.query(LedgerEntry).count() == 2
    assert db.query(Notification).count() == 0
