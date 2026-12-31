from fastapi import Depends, HTTPException, Request
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import COOKIE_NAME
from app.db.session import get_db
from app.models import User
from app.models.enums import EmployerType


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE_NAME)
    try:
        settings = get_settings()
        payload = jwt.decode(token or "", settings.jwt_secret_key.get_secret_value(),
                             algorithms=[settings.jwt_algorithm],
                             options={"require_exp": True, "require_sub": True})
        user = db.get(User, int(payload["sub"]))
        if (not user or not user.is_active or payload.get("ver") != user.token_version
                or (settings.environment == "production" and user.email.endswith("@empower.demo"))):
            raise ValueError("Invalid session")
        return user
    except (JWTError, ValueError, TypeError, KeyError):
        raise HTTPException(status_code=401, detail="Please sign in")


def require_worker_profile(user: User = Depends(get_current_user)):
    if not user.worker_profile or not user.worker_profile.onboarding_completed:
        raise HTTPException(403, "Complete worker onboarding")
    return user.worker_profile


def require_employer_profile(user: User = Depends(get_current_user)):
    if not user.employer_profile or not user.employer_profile.onboarding_completed:
        raise HTTPException(403, "Complete employer onboarding")
    return user.employer_profile


def require_org_employer(profile=Depends(require_employer_profile)):
    if profile.employer_type != EmployerType.ORGANIZATION:
        raise HTTPException(403, "Organization workspace required")
    return profile


def require_admin(user: User = Depends(get_current_user)):
    if not user.is_admin:
        raise HTTPException(403, "Administrator access required")
    return user
