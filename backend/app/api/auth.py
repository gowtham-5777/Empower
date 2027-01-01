from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.activity_service import record_platform_event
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
from app.schemas.auth import ChangePasswordInput, LoginInput, RegisterInput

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
    if data.email == "pilot-showcase@empower.internal":
        raise HTTPException(422, "Please use a private email address")
    if get_settings().environment == "production" and data.email.endswith(
        "@empower.demo"
    ):
        raise HTTPException(422, "Please use a private email address")
    user = User(
        email=str(data.email),
        phone=data.phone,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    try:
        db.flush()
        record_platform_event(
            db,
            actor=user,
            event_category="AUTH",
            event_type="USER_REGISTERED",
            summary="Registered an account.",
            request=request,
        )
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
    if (
        not user
        or not valid
        or user.email == "pilot-showcase@empower.internal"
        or not user.is_active
        or (
            get_settings().environment == "production"
            and user.email.endswith("@empower.demo")
        )
    ):
        record_platform_event(
            db,
            actor_email=str(data.email),
            actor_role_context="ANONYMOUS",
            event_category="AUTH",
            event_type="LOGIN_FAILED",
            summary="Sign-in failed.",
            request=request,
        )
        db.commit()
        raise HTTPException(401, "Invalid email or password")
    record_platform_event(
        db,
        actor=user,
        event_category="AUTH",
        event_type="LOGIN_SUCCESS",
        summary="Signed in.",
        request=request,
    )
    db.commit()
    set_auth_cookie(response, user)
    return user_response(user)


@router.post("/change-password", status_code=204)
@limiter.limit("5/minute")
def change_password(
    request: Request,
    data: ChangePasswordInput,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    password = data.new_password
    if password == data.current_password:
        raise HTTPException(400, "Choose a different password")
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise HTTPException(400, "Include both letters and numbers")
    changed = db.execute(
        update(User)
        .where(
            User.id == user.id, User.token_version == user.token_version, User.is_active
        )
        .values(
            password_hash=hash_password(password), token_version=User.token_version + 1
        )
    )
    if changed.rowcount != 1:
        raise HTTPException(401, "Session expired")
    record_platform_event(
        db,
        actor=user,
        event_category="AUTH",
        event_type="PASSWORD_CHANGED",
        summary="Changed password.",
        request=request,
    )
    set_auth_cookie(response, user)
    db.commit()


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.execute(
        update(User)
        .where(User.id == user.id)
        .values(token_version=User.token_version + 1)
    )
    record_platform_event(
        db,
        actor=user,
        event_category="AUTH",
        event_type="LOGOUT",
        summary="Signed out.",
        request=request,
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
    record_platform_event(
        db,
        actor=user,
        event_category="AUTH",
        event_type="LOGIN_SUCCESS",
        summary="Signed in.",
        request=request,
    )
    db.commit()
    set_auth_cookie(response, user)
    return user_response(user)
