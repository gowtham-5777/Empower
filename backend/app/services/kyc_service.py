"""Deterministic sandbox checks. No registry or biometric claims."""

from abc import ABC, abstractmethod
from datetime import date
from difflib import SequenceMatcher
import hmac
import re
from fastapi import HTTPException
from sqlalchemy import select, text
from app.core.config import get_settings
from app.models import VerificationDocument as Doc

PATTERNS = {
    "PAN": r"[A-Z]{3}P[A-Z][0-9]{4}[A-Z]",
    "DRIVING_LICENSE": r"[A-Z]{2}[0-9]{13}",
    "PASSPORT": r"[A-Z][1-9][0-9]{5}[1-9]",
    "GSTIN": r"[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]",
    "AADHAAR_OKYC": r"[2-9][0-9]{11}",
    "VOTER_ID": r"[A-Z]{3}[0-9]{7}",
    "STUDENT_ID": r"[A-Z0-9][A-Z0-9/]{3,22}[A-Z0-9]",
    "TRADE_LICENSE": r"[A-Z0-9][A-Z0-9/]{4,30}[A-Z0-9]",
}
CLASSES = {"LMV", "MCWG", "MCWOG", "TRANS", "HMV", "HGMV", "HPMV", "MGV", "MPV"}
PERMUTATIONS = (
    "0123456789",
    "1576283094",
    "5803796142",
    "8916043527",
    "9453126870",
    "4286573901",
    "2793806415",
    "7046913258",
)


def verhoeff(number):
    # Dihedral group D5, digits 5–9 represent reflections.
    state = 0
    for i, digit in enumerate(reversed(number)):
        value = int(PERMUTATIONS[i % 8][int(digit)])
        rotation = (state + (-value if state >= 5 else value)) % 5
        state = rotation + 5 * ((state >= 5) != (value >= 5))
    return state == 0


def gst_checksum(number):
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    total = 0
    for i, char in enumerate(number[:-1]):
        high, low = divmod(alphabet.index(char) * (1 + i % 2), 36)
        total += high + low
    return alphabet[-total % 36] == number[-1]


def valid_number(kind, number, organization=False):
    pattern = PATTERNS[kind]
    if kind == "PAN" and organization:
        pattern = pattern.replace("P", "[ABCFGHLJT]")
    if not re.fullmatch(pattern, number):
        return False
    if kind == "GSTIN":
        return gst_checksum(number)
    if kind == "AADHAAR_OKYC":
        return verhoeff(number)
    return True


def identity(kind, raw, organization):
    number = re.sub(r"[\s-]", "", raw.upper())
    secret = get_settings().jwt_secret_key.get_secret_value().encode()
    fingerprint = hmac.digest(secret, f"{kind}:{number}".encode(), "sha256").hex()
    valid = valid_number(kind, number, organization)
    mask = (
        "OKYC-TOKEN-" + fingerprint[:12]
        if kind == "AADHAAR_OKYC"
        else "****" + number[-4:]
    )
    return fingerprint, mask, valid


def duplicate(db, doc):
    # Serialize competing submissions even when no row exists yet.
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT pg_advisory_xact_lock(:key)"),
            {"key": int(doc.document_fingerprint[:15], 16)},
        )
    return (
        db.scalar(
            select(Doc.id).where(
                Doc.document_fingerprint == doc.document_fingerprint,
                Doc.user_id != doc.user_id,
                Doc.status.in_(["APPROVED", "PENDING"]),
            )
        )
        is not None
    )


def quality(metrics):
    if metrics.get("corrupt"):
        return 0
    if metrics.get("pdf"):
        return 10
    if not 15 <= metrics["brightness"] <= 248 or metrics["sharpness"] < 12:
        return 0
    return 20


class KYCProviderAdapter(ABC):
    @abstractmethod
    def assess(self, doc, valid, duplicate_id, expected, submitted, image, selfie): ...


class RealisticSandboxKYCAdapter(KYCProviderAdapter):
    def assess(self, doc, valid, duplicate_id, expected, submitted, image, selfie):
        flags = []
        reasons = []

        def flag(code, message):
            flags.append(code)
            reasons.append(message)

        today = date.today()
        dob = doc.holder_dob
        expiry = doc.expiry_date
        if not valid:
            flag(
                "INVALID_NUMBER",
                f"Check the {doc.doc_type.replace('_',' ')} format and checksum.",
            )
        if duplicate_id:
            flag(
                "DUPLICATE_IDENTITY", "Another account holds this ID. Contact support."
            )
        if (
            dob
            and today.year
            - dob.year
            - ((today.month, today.day) < (dob.month, dob.day))
            < 18
        ):
            flag("UNDER_18", "The holder must be at least 18.")
        if doc.doc_type in ("DRIVING_LICENSE", "PASSPORT") and not expiry:
            flag("MISSING_EXPIRY", "Supply the expiry date.")
        if expiry and expiry <= today:
            flag("EXPIRED", "Submit an unexpired document.")
        if doc.doc_type == "DRIVING_LICENSE" and doc.license_class not in CLASSES:
            flag("INVALID_CLASS", "Choose a valid driving license class.")
        points = quality(image)
        if image.get("corrupt") or (selfie and selfie.get("corrupt")):
            flag("CORRUPT_IMAGE", "Unreadable image. Upload a fresh photo.")
        elif not points:
            flag("UNREADABLE", "Retake the document in even lighting with sharp focus.")
        critical = bool(flags)
        similarity = SequenceMatcher(
            None, expected.casefold().strip(), submitted.casefold().strip()
        ).ratio()
        name_review = similarity < 0.92 or "FLAG" in submitted.upper()
        if name_review:
            flag("NAME_REVIEW", "Confirm the holder name against the profile.")
        if points == 10:
            flag("PDF_REVIEW", "PDF needs visual review.")
        if not selfie or not quality(selfie):
            flag("SELFIE_REVIEW", "Provide a clear selfie for automatic review.")
        pillars = dict(
            format=30 if valid else 0,
            registry=0 if critical else 15 if name_review else 30,
            image=points,
            selfie=(
                0
                if not selfie or not quality(selfie)
                else 10 if flags else 20 if dob else 15
            ),
        )
        score = sum(pillars.values())
        doc.auto_score = score
        doc.analysis_report_json = dict(
            pillars=pillars,
            quality=image,
            selfie_quality=selfie,
            name_similarity=round(similarity, 2),
            risk_flags=flags,
            reasons=reasons,
        )
        doc.reviewer_notes = " ".join(reasons) or None
        if critical or score < 50:
            doc.auto_verdict, doc.status = "AUTO_REJECTED", "REJECTED"
        elif flags or score < 85:
            doc.auto_verdict, doc.status = "MANUAL_REVIEW", "PENDING"
        else:
            doc.auto_verdict, doc.status = "AUTO_VERIFIED", "APPROVED"


def provider():
    selected = get_settings().kyc_provider
    if selected == "sandbox":
        return RealisticSandboxKYCAdapter()
    raise HTTPException(503, f"{selected} verification adapter is not configured.")


def serialize(doc):
    base = f"/api/verifications/{doc.id}/file?kind="
    legacy = not doc.auto_verdict and not doc.file_url.startswith("demo:")
    return dict(
        id=doc.id,
        target_profile_type=doc.target_workspace,
        doc_type=doc.doc_type,
        document_number_masked=doc.document_number_masked or doc.doc_number_masked,
        doc_number_masked=doc.doc_number_masked,
        created_at=doc.created_at,
        status=doc.status,
        verified_at=doc.verified_at,
        expiry_date=doc.expiry_date,
        license_class=doc.license_class,
        auto_verdict=doc.auto_verdict,
        auto_score=doc.auto_score,
        analysis_report_json=doc.analysis_report_json,
        reviewer_notes=doc.reviewer_notes,
        kyc_provider=doc.kyc_provider,
        document_url=base + "document" if doc.storage_key or legacy else None,
        selfie_url=base + "selfie" if doc.selfie_storage_key else None,
    )
