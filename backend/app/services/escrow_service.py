import secrets
import hashlib
import hmac
import sys

import httpx
from app.services.activity_service import track
from app.core.config import get_settings
from app.models import EscrowRecord, LedgerEntry
from app.models.enums import AccountBucket as B
from app.models.enums import EngagementStatus
from app.models.enums import EntryType as T
from app.models.enums import EscrowMode as M
from app.models.enums import EscrowStatus as S
from app.services.engagement_service import escrow_for, notify, require
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError


def credentials(e, uid):
    if uid != e.employer_id:
        raise HTTPException(403, "Employer only")
    cfg = get_settings()
    key, secret = (
        cfg.razorpay_key_id.strip(),
        cfg.razorpay_key_secret.get_secret_value().strip(),
    )
    if any(v.startswith("rzp_live_") for v in (key, secret)):
        raise HTTPException(400, "Live keys blocked. Razorpay Test Mode only.")
    if key and not key.startswith("rzp_test_"):
        raise HTTPException(400, "Expected rzp_test_ key")
    require(
        e.status == EngagementStatus.ACTIVE
        and e.worker_signed_at
        and e.employer_signed_at
    )
    return key, secret


def gateway_enabled():
    return get_settings().environment != "test" and "pytest" not in sys.modules


def gateway_order(key, secret, amount, eid):
    try:
        res = httpx.post(
            "https://api.razorpay.com/v1/orders",
            auth=(key, secret),
            json={"amount": amount, "currency": "INR", "receipt": f"agreement_{eid}"},
            timeout=10,
        )
        res.raise_for_status()
        order = res.json()["id"]
        if (
            not isinstance(order, str)
            or not order.startswith("order_")
            or len(order) > 100
        ):
            raise ValueError()
        return order
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise HTTPException(502, "Razorpay Test order failed") from None


def create_order(db, e, uid):
    key, secret = credentials(e, uid)
    amount = int(e.agreed_amount * 100)
    s = escrow_for(db, e)
    if s:
        require(s.status == S.INITIATED)
    else:
        mode = (
            M.SANDBOX_RAZORPAY
            if key and secret and gateway_enabled()
            else M.SANDBOX_SIMULATED
        )
        s = EscrowRecord(
            engagement_id=e.id,
            mode=mode,
            gross_amount=e.agreed_amount,
            platform_fee_amount=e.platform_fee_amount,
            net_worker_amount=e.net_worker_amount,
        )
        db.add(s)
    gateway = s.mode == M.SANDBOX_RAZORPAY
    if gateway and not (key and secret and gateway_enabled()):
        raise HTTPException(409, "Test gateway unavailable")
    if not s.razorpay_order_id:
        s.razorpay_order_id = (
            gateway_order(key, secret, amount, e.id)
            if gateway
            else f"order_sandbox_{e.id}"
        )
        db.flush()
        track(
            db,
            uid,
            "EMPLOYER",
            "ESCROW",
            "ESCROW_ORDER_CREATED",
            "escrow",
            s.id,
            "Created a sandbox payment order.",
            amount=str(s.gross_amount),
        )
    db.commit()
    return dict(
        escrow_id=s.id,
        mode="RAZORPAY_TEST" if gateway else "SANDBOX_SIMULATOR",
        key_id=key if gateway else None,
        order_id=s.razorpay_order_id,
        amount_paise=amount,
        gross_amount=s.gross_amount,
        fee_amount=s.platform_fee_amount,
        net_worker_amount=s.net_worker_amount,
    )


def post_entries(db, s, event, source, credits):
    if sum(credits.values()) != s.gross_amount:
        raise ValueError("Unbalanced posting")
    for bucket, amount in [(source, s.gross_amount), *credits.items()]:
        if amount:
            db.add(
                LedgerEntry(
                    escrow_id=s.id,
                    idempotency_key=f"{s.id}:{event}:{bucket}",
                    entry_type=T.DEBIT if bucket == source else T.CREDIT,
                    account_bucket=bucket,
                    amount=amount,
                    note=event,
                )
            )


def release(db, s):
    post_entries(
        db,
        s,
        "Release",
        B.ESCROW_HOLD,
        {B.WORKER_PAYOUT: s.net_worker_amount, B.PLATFORM_FEE: s.platform_fee_amount},
    )
    s.status = S.RELEASED


def verify(db, e, uid, p):
    key, secret = credentials(e, uid)
    s = escrow_for(db, e)
    require(s and s.status in (S.INITIATED, S.FUNDS_HELD))
    if s.razorpay_order_id != p.razorpay_order_id:
        raise HTTPException(400, "Order mismatch")
    pid = p.razorpay_payment_id
    if s.mode == M.SANDBOX_RAZORPAY:
        if not key or not secret:
            raise HTTPException(409, "Missing test credentials")
        expected = hmac.new(
            secret.encode(), f"{s.razorpay_order_id}|{pid}".encode(), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected.encode(), p.razorpay_signature.encode()):
            raise HTTPException(400, "Invalid payment signature")
    elif pid != f"pay_sandbox_{e.id}":
        raise HTTPException(400, "Invalid simulator payment")
    if s.status == S.FUNDS_HELD:
        require(s.razorpay_payment_id == pid)
        return s
    s.razorpay_payment_id = pid
    e.start_otp_code = f"{secrets.randbelow(10000):04d}"
    s.status = S.FUNDS_HELD
    post_entries(db, s, "Funding", B.EMPLOYER_SANDBOX, {B.ESCROW_HOLD: s.gross_amount})
    notify(db, e, uid, "Sandbox escrow funded")
    try:
        track(
            db,
            uid,
            "EMPLOYER",
            "ESCROW",
            "ESCROW_FUNDED",
            "escrow",
            s.id,
            "Verified payment and funded sandbox escrow.",
            amount=str(s.gross_amount),
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Payment already recorded") from None
    return s


def audit(db, e):
    s = escrow_for(db, e)
    if not s:
        raise HTTPException(404, "Escrow not initiated")
    rows = db.scalars(
        select(LedgerEntry)
        .filter_by(escrow_id=s.id)
        .order_by(LedgerEntry.created_at, LedgerEntry.id)
    )
    return dict(vars(s), platform_fee_pct=e.platform_fee_pct, ledger_entries=list(rows))
