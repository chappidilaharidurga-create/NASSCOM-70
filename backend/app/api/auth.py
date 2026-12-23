from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limit import client_identifier, rate_limiter
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models.entities import User, UserActivity
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_auth_cookie(response: Response, token: str, max_age_seconds: int) -> None:
    s = get_settings()
    response.set_cookie(
        key=s.COOKIE_NAME,
        value=token,
        httponly=True,
        secure=s.COOKIE_SECURE,
        samesite=s.COOKIE_SAMESITE,
        max_age=max_age_seconds,
        path="/",
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    s = get_settings()
    rate_limiter.check(f"auth:{client_identifier(request)}", s.AUTH_RATE_LIMIT_PER_MINUTE)

    normalized_email = payload.email.lower().strip()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        organization=payload.organization.strip() if payload.organization else None,
        role="user",
        last_login_at=datetime.now(UTC),
    )
    db.add(user)
    db.flush()
    db.add(UserActivity(user_id=user.id, action="USER_REGISTERED", resource_type="user", resource_id=user.id))
    db.commit()
    db.refresh(user)

    token, expires_at = create_access_token(user.id, user.role)
    _set_auth_cookie(response, token, s.ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    return AuthResponse(user=UserResponse.model_validate(user), expires_at=expires_at)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    s = get_settings()
    rate_limiter.check(f"auth:{client_identifier(request)}", s.AUTH_RATE_LIMIT_PER_MINUTE)

    normalized_email = payload.email.lower().strip()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    user.last_login_at = datetime.now(UTC)
    db.add(UserActivity(user_id=user.id, action="USER_LOGIN", resource_type="user", resource_id=user.id))
    db.commit()
    db.refresh(user)

    token, expires_at = create_access_token(user.id, user.role)
    _set_auth_cookie(response, token, s.ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    return AuthResponse(user=UserResponse.model_validate(user), expires_at=expires_at)


@router.post("/logout", response_model=MessageResponse)
def logout(response: Response) -> MessageResponse:
    s = get_settings()
    response.delete_cookie(key=s.COOKIE_NAME, path="/")
    return MessageResponse(message="Signed out successfully.")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)
