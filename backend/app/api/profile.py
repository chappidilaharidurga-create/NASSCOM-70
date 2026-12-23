from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, hash_password, verify_password
from app.db.session import get_db
from app.models.entities import User, UserActivity
from app.schemas.auth import ChangePasswordRequest, ProfileUpdateRequest, UserResponse
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=UserResponse)
def get_profile(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.patch("", response_model=UserResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.organization is not None:
        current_user.organization = payload.organization.strip() or None
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language

    db.add(
        UserActivity(
            user_id=current_user.id,
            action="PROFILE_UPDATED",
            resource_type="user",
            resource_id=current_user.id,
        )
    )
    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from your current password.",
        )
    current_user.password_hash = hash_password(payload.new_password)
    db.add(
        UserActivity(
            user_id=current_user.id,
            action="PASSWORD_CHANGED",
            resource_type="user",
            resource_id=current_user.id,
        )
    )
    db.commit()
    return MessageResponse(message="Password updated successfully.")
