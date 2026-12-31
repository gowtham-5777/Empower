from datetime import datetime, timedelta, timezone

from jose import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from app.core.config import get_settings

password_hasher = (
    PasswordHash((Argon2Hasher(time_cost=1, memory_cost=1024, parallelism=1),))
    if get_settings().environment == "test" and get_settings().database_url.startswith("sqlite")
    else PasswordHash.recommended()
)
DUMMY_HASH = password_hasher.hash("not-a-real-user-password")
COOKIE_NAME = "empower_session"


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hasher.verify(password, hashed)


def create_access_token(user) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    return jwt.encode({
        "sub": str(user.id), "ver": user.token_version, "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }, settings.jwt_secret_key.get_secret_value(), algorithm=settings.jwt_algorithm)


def set_auth_cookie(response, user):
    settings = get_settings()
    response.set_cookie(
        COOKIE_NAME, create_access_token(user), httponly=True,
        secure=settings.environment == "production", samesite="lax", path="/",
        max_age=settings.access_token_expire_minutes * 60,
    )
