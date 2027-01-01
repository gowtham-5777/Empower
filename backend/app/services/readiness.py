from datetime import date
from sqlalchemy import func, select
from app.models import VerificationDocument as Doc


def readiness(db, p):
    expiry = db.scalar(
        select(func.max(Doc.expiry_date)).filter_by(
            user_id=p.user_id,
            target_workspace="WORKER",
            doc_type="DRIVING_LICENSE",
            status="APPROVED",
        )
    )
    checklist = dict(
        full_name=bool(p.full_name.strip()),
        phone=bool(p.user.phone),
        city_locality=bool(p.city_id and p.locality_id),
        preferred_categories=bool(p.primary_category_ids),
        skills=any(s.strip() for s in p.skills),
        expected_wage=p.expected_wage > 0,
        verified_identity=p.verification_status == "VERIFIED",
    )
    missing = [k for k, v in checklist.items() if not v]
    return dict(
        checklist=checklist,
        missing=missing,
        completion_pct=round(100 * sum(checklist.values()) / len(checklist)),
        can_apply=not missing and p.onboarding_completed,
        has_verified_id=checklist["verified_identity"],
        has_valid_driving_license=bool(expiry and expiry > date.today()),
        driving_license_expiry=expiry,
    )
