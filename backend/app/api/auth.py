from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import get_current_user
from app.core.rate_limit import limiter
from app.core.security import (
    COOKIE_NAME,
    DUMMY_HASH,
    hash_password,
    set_auth_cookie,
    verify_password,
)
from app.db.session import get_db
from app.models import User
from app.schemas.auth import LoginInput, RegisterInput

router = APIRouter(prefix="/api/auth", tags=["auth"])


def profile_summary(profile):
    if profile is None:
        return None
    return jsonable_encoder(
        {
            "id": profile.id,
            "onboarding_completed": profile.onboarding_completed,
            "verification_status": profile.verification_status,
            **(
                {
                    "employer_type": profile.employer_type,
                    "display_name": profile.display_name,
                    "business_name": profile.business_name,
                }
                if hasattr(profile, "employer_type")
                else {"full_name": profile.full_name}
            ),
        }
    )


def user_response(user):
    return {
        "id": user.id,
        "email": user.email,
        "phone": user.phone,
        "is_admin": user.is_admin,
        "worker_profile": profile_summary(user.worker_profile),
        "employer_profile": profile_summary(user.employer_profile),
    }


@router.post("/register", status_code=201)
@limiter.limit("5/minute")
def register(
    request: Request,
    data: RegisterInput,
    response: Response,
    db: Session = Depends(get_db),
):
    if get_settings().environment == "production" and data.email.endswith("@empower.demo"):
        raise HTTPException(422, "Please use a private email address")
    user = User(
        email=str(data.email),
        phone=data.phone,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email or phone already exists")
    set_auth_cookie(response, user)
    return user_response(user)


@router.post("/login")
@limiter.limit("10/minute")
def login(
    request: Request,
    data: LoginInput,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.email == str(data.email)))
    valid = verify_password(data.password, user.password_hash if user else DUMMY_HASH)
    if not user or not valid or not user.is_active or (
        get_settings().environment == "production" and user.email.endswith("@empower.demo")
    ):
        raise HTTPException(401, "Invalid email or password")
    set_auth_cookie(response, user)
    return user_response(user)


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.execute(
        update(User)
        .where(User.id == user.id)
        .values(token_version=User.token_version + 1)
    )
    db.commit()
    response.delete_cookie(
        COOKIE_NAME,
        path="/",
        secure=get_settings().environment == "production",
        httponly=True,
        samesite="lax",
    )


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_response(user)


@router.get("/session")
def session(request: Request, db: Session = Depends(get_db)):
    try:
        return user_response(get_current_user(request, db))
    except HTTPException as error:
        if error.status_code != 401:
            raise
        return None


@router.post("/demo/{role}")
@limiter.limit("10/minute")
def demo(
    request: Request, role: str, response: Response, db: Session = Depends(get_db)
):
    settings = get_settings()
    if role not in {"admin", "organization", "worker", "individual"} or (
        settings.environment == "production"
    ):
        raise HTTPException(404, "Portfolio demo disabled")
    user = db.scalar(select(User).where(User.email == f"{role}@empower.demo"))
    if (
        not user
        or not user.is_active
        or not verify_password(
            settings.demo_password.get_secret_value(), user.password_hash
        )
    ):
        raise HTTPException(401, "Demo account unavailable")
    set_auth_cookie(response, user)
    return user_response(user)
