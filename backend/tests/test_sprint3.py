import hmac
from decimal import Decimal

import httpx
import pytest
from app.core.config import get_settings
from app.core.dependencies import get_current_user
from app.main import app
from app.models import (
    Application,
    Dispute,
    EmployerProfile,
    Engagement,
    Job,
    LedgerEntry,
    User,
    WorkerProfile,
)
from app.services import application_service, escrow_service
from pydantic import SecretStr


@pytest.fixture
def flow(client, db, monkeypatch):
    cfg = get_settings()
    monkeypatch.setattr(cfg, "razorpay_key_id", "")
    monkeypatch.setattr(cfg, "razorpay_key_secret", SecretStr(""))
    a = db.query(Application).order_by(Application.id).first()
    job = db.get(Job, a.job_id)
    application_service.change(
        db,
        job.id,
        [a.id],
        "ACCEPTED",
        owner=db.get(User, job.employer_id).employer_profile,
    )
    e = db.query(Engagement).one()
    users = {
        "w": e.worker_id,
        "e": e.employer_id,
        "x": db.query(User).filter_by(is_admin=True).one().id,
    }

    def call(role, path, code=200, body=None, method="POST"):
        actor = db.get(User, users[role])
        app.dependency_overrides[get_current_user] = lambda: actor
        url = "/api/" + (
            path[1:] if path.startswith("/") else f"engagements/{e.id}/" + path
        )
        r = client.request(method, url, json=body)
        assert r.status_code == code, (url, r.text)
        return r.json()

    return call, e


def signed(call):
    assert call("w", "sign")["status"] == "PENDING_SIGNATURE"
    assert call("e", "sign")["status"] == "ACTIVE"


ORDER = "escrow/create-order"
VERIFY = "escrow/verify-payment"
FEEDBACK = dict(rating=4, comment="Good work")


def funded(call, e):
    signed(call)
    order = call("e", ORDER)
    assert order == call("e", ORDER)
    assert order["mode"] == "SANDBOX_SIMULATOR"
    payment = dict(
        razorpay_order_id=order["order_id"], razorpay_payment_id=f"pay_sandbox_{e.id}"
    )
    call("w", VERIFY, 403, payment)
    for _ in range(2):
        assert call("e", VERIFY, body=payment)["status"] == "FUNDS_HELD"


def test_guards(flow):
    call, e = flow
    call("x", f"/engagements/{e.id}", 403, method="GET")
    call("x", "sign", 403)
    assert call("w", "/engagements/my?role=employer", method="GET") == []
    assert call("w", "/engagements/my?role=worker", method="GET")[0]["id"] == e.id
    call("e", "sign")
    call("e", "sign", 409)
    call("e", ORDER, 409)
    call("w", "sign")
    call("w", ORDER, 403)
    call("w", "start-work", 409)
    call("e", "confirm-completion", 409)
    call("e", "reviews", 409, FEEDBACK)
    call("x", "escrow", 403, method="GET")


def test_gateway(flow, monkeypatch, db):
    call, e = flow
    signed(call)
    cfg = get_settings()
    monkeypatch.setattr(cfg, "razorpay_key_id", "rzp_live_example")
    call("e", ORDER, 400)
    monkeypatch.setattr(cfg, "razorpay_key_id", "rzp_test_example")
    monkeypatch.setattr(cfg, "razorpay_key_secret", SecretStr("testsecret"))

    def post(url, auth, json, timeout):
        assert auth == ("rzp_test_example", "testsecret")
        assert url == "https://api.razorpay.com/v1/orders"
        assert json["amount"] == e.agreed_amount * 100 and json["currency"] == "INR"
        return httpx.Response(
            200, json={"id": "order_test"}, request=httpx.Request("POST", url)
        )

    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(escrow_service, "gateway_enabled", lambda: True)
    assert call("e", ORDER)["mode"] == "RAZORPAY_TEST"
    payment = dict(
        razorpay_order_id="order_test",
        razorpay_payment_id="pay_test",
        razorpay_signature="bad",
    )
    call("e", VERIFY, 400, payment)
    payment["razorpay_signature"] = hmac.digest(
        b"testsecret", b"order_test|pay_test", "sha256"
    ).hex()
    call("e", VERIFY, 400, dict(payment, razorpay_order_id="other"))
    assert not db.query(LedgerEntry).count()
    for _ in range(2):
        call("e", VERIFY, body=payment)
    assert db.query(LedgerEntry).count() == 2


@pytest.mark.parametrize("phase", [0, 1, 2])
def test_freeze(flow, db, phase):
    call, e = flow
    funded(call, e)
    if phase:
        call("w", "start-work")
    if phase == 2:
        call("w", "request-completion")
    data = dict(
        reason_category="Scope",
        description="Additional work",
        evidence_urls=["https://example.org/photo"],
    )
    assert (
        call("e" if phase == 1 else "w", "dispute", body=data)["status"] == "DISPUTED"
    )
    call("w", "dispute", 409, data)
    call("e", "confirm-completion", 409)
    assert call("w", "escrow", method="GET")["status"] == "DISPUTED"
    assert db.query(Dispute).one().evidence_urls == data["evidence_urls"]
    assert db.query(LedgerEntry).count() == 2


def test_release_and_reviews(flow, db):
    call, e = flow
    funded(call, e)
    call("w", "request-completion", 409)
    call("w", "start-work")
    call("e", "start-work", 409)
    call("e", "request-completion", 403)
    call("w", "request-completion")
    call("w", "confirm-completion", 403)
    assert call("e", "confirm-completion")["can_review"]
    call("e", "confirm-completion", 409)
    audit = call("w", "escrow", method="GET")
    rows = audit["ledger_entries"]
    assert audit["status"] == "RELEASED" and len(rows) == 5
    assert [Decimal(r["amount"]) for r in rows] == [e.agreed_amount] * 3 + [
        e.net_worker_amount,
        e.platform_fee_amount,
    ]
    for group in (rows[:2], rows[2:]):
        assert (
            sum(
                Decimal(r["amount"]) * (1 if r["entry_type"] == "DEBIT" else -1)
                for r in group
            )
            == 0
        )
    call("x", "reviews", 403, FEEDBACK)
    for rating in (0, 6, 3.5, True):
        call("e", "reviews", 422, dict(FEEDBACK, rating=rating))
    call("e", "reviews", body=FEEDBACK)
    call("e", "reviews", 409, FEEDBACK)
    call("w", "reviews", body=dict(FEEDBACK, rating=5))
    for role, model, uid, score in [
        ("worker", WorkerProfile, e.worker_id, 4),
        ("employer", EmployerProfile, e.employer_id, 5),
    ]:
        assert db.query(model).filter_by(user_id=uid).one().avg_rating == score
        result = call("x", f"/users/{uid}/reviews?role={role}", method="GET")
        assert Decimal(result["avg_rating"]) == score and result["total_reviews"] == 1


def test_chat_and_alerts(flow, db):
    call, e = flow
    path = "/conversations"
    data = dict(job_id=e.job_id, worker_id=e.worker_id)
    call("x", path, 403, data)
    call(
        "e",
        path,
        403,
        dict(data, worker_id=db.query(User).filter_by(is_admin=True).one().id),
    )
    thread = call("w", path, body=data)
    assert thread == call("e", path, body=data)
    url = f"{path}/{thread['id']}/messages"
    call("x", url, 403, method="GET")
    call("x", url, 403, {"body": "spam"})
    for body in ("First", "Second"):
        call("w", url, body={"body": body})
    assert call("e", url + "?limit=1&offset=1", method="GET")[0]["body"] == "First"
    assert call("e", path, method="GET")[0]["last_message"] == "Second"
    assert call("x", path, method="GET") == []
    inbox = "/notifications"
    result = call("e", inbox, method="GET")
    assert result["unread_count"] == 2
    mark = inbox + f"/{result['notifications'][0]['id']}/read"
    call("x", mark, 404, method="PATCH")
    call("w", inbox + "/read-all")
    call("e", mark, method="PATCH")
    assert call("e", inbox, method="GET")["unread_count"] == 1
    call("e", inbox + "/read-all")
    assert not call("e", inbox, method="GET")["unread_count"]


def test_recalculate_multiple_reviews(flow, db):
    call, e = flow
    a = db.query(Application).filter(Application.id != e.application_id).one()
    second = application_service.engagement(db.get(Job, a.job_id), a)
    e.status = second.status = "COMPLETED"
    db.add(second)
    db.commit()
    call("e", "reviews", body=FEEDBACK)

    from app.services.review_service import submit
    from app.schemas.review import Feedback

    submit(db, second, second.employer_id, Feedback(rating=3, comment="Good"))
    p = db.query(WorkerProfile).filter_by(user_id=e.worker_id).one()
    assert p.total_reviews == 2 and p.avg_rating == Decimal("3.50")
    assert len(call("w", "/engagements/my?role=worker", method="GET")) == 2
