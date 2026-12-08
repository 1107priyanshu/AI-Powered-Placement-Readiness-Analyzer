from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.rate_limit import limiter
from core.security import create_access_token, get_current_user, hash_password, verify_password
from database.session import get_db
from models.user import User
from schemas.common import AuthResponse, Message, UserPublic
from schemas.requests import LoginRequest, PasswordChange, ProfileUpdate, RegisterRequest
from services.activity_service import log_activity

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        university=payload.university.strip() if payload.university else None,
        is_active=True,
    )
    db.add(user)
    db.flush()
    log_activity(db, user.id, "auth_register", "Created student account", "user", user.id)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return AuthResponse(access_token=token, user=UserPublic.model_validate(user))


@router.post("/login", response_model=AuthResponse)
@limiter.limit("30/minute")
def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    log_activity(db, user.id, "auth_login", "Signed in to workspace", "user", user.id)
    db.commit()
    token = create_access_token(user.id, user.email)
    return AuthResponse(access_token=token, user=UserPublic.model_validate(user))


@router.get("/me", response_model=UserPublic)
def me(current_user: User = Depends(get_current_user)) -> UserPublic:
    return UserPublic.model_validate(current_user)


@router.patch("/profile", response_model=UserPublic)
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPublic:
    current_user.full_name = payload.full_name.strip()
    current_user.phone = payload.phone.strip() if payload.phone else None
    current_user.university = payload.university.strip() if payload.university else None
    current_user.degree = payload.degree.strip() if payload.degree else None
    current_user.graduation_year = payload.graduation_year
    current_user.headline = payload.headline.strip() if payload.headline else None

    log_activity(db, current_user.id, "profile_updated", "Updated student profile details", "user", current_user.id)
    db.commit()
    db.refresh(current_user)
    return UserPublic.model_validate(current_user)


@router.post("/password", response_model=Message)
@limiter.limit("10/minute")
def change_password(
    request: Request,
    payload: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Message:
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from current password.",
        )
    current_user.hashed_password = hash_password(payload.new_password)
    log_activity(db, current_user.id, "password_changed", "Changed account password", "user", current_user.id)
    db.commit()
    return Message(detail="Password updated successfully.")


@router.post("/logout", response_model=Message)
def logout(current_user: User = Depends(get_current_user)) -> Message:
    return Message(detail="Logged out. Clear your local session token.")
