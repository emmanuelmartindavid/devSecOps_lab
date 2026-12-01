import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, Field
from sqlalchemy import select

from .models import User

router = APIRouter(prefix="/auth", tags=["auth"])
password_hasher = PasswordHash.recommended()
dummy_hash = password_hasher.hash(secrets.token_urlsafe(32))
bearer = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=1024)


def signing_key(request: Request) -> str:
    key = request.app.state.settings.jwt_secret
    if len(key) < 32:
        raise HTTPException(503, "Authentication is not configured")
    return key


def unauthorized():
    return HTTPException(401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"})


@router.post("/login")
def login(data: LoginRequest, request: Request):
    key = signing_key(request)
    with request.app.state.session_factory() as session:
        user = session.scalar(select(User).where(User.username == data.username))
        valid = password_hasher.verify(data.password, user.password_hash if user else dummy_hash)
        if not user or not valid:
            raise unauthorized()
        now = datetime.now(UTC)
        token = jwt.encode(
            {"sub": str(user.id), "iat": now, "exp": now + timedelta(minutes=30),
             "iss": "secureops", "aud": "secureops-api"},
            key, algorithm="HS256",
        )
        return {"access_token": token, "token_type": "bearer", "expires_in": 1800}  # nosec B105 - OAuth token type, not a secret


def current_user(
    request: Request, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
):
    key = signing_key(request)
    if credentials is None:
        raise unauthorized()
    try:
        claims = jwt.decode(
            credentials.credentials, key, algorithms=["HS256"],
            issuer="secureops", audience="secureops-api",
            options={"require": ["sub", "exp", "iat"]},
        )
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
        raise unauthorized() from exc
    with request.app.state.session_factory() as session:
        user = session.get(User, user_id)
        if user is None:
            raise unauthorized()
        return user


def require_roles(*roles: str):
    def authorize(user: Annotated[User, Depends(current_user)]):
        if user.role not in roles:
            raise HTTPException(403, "Insufficient permissions")
        return user
    return authorize


@router.get("/me")
def me(user: Annotated[User, Depends(current_user)]):
    return {"id": user.id, "username": user.username, "role": user.role}


@router.get("/admin")
def admin(user: Annotated[User, Depends(require_roles("admin"))]):
    return {"role": user.role}
