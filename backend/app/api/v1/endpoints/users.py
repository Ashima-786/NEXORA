"""User profile and account security endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NexoraException
from app.core.security import hash_password, verify_password
from app.dependencies.auth import AuthContext, get_auth_context
from app.models.user import UserProfile
from app.schemas.user import (
    PasswordChangeRequest,
    UserOut,
    UserProfileOut,
    UserProfileUpdate,
)
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/users", tags=["Users"])


def _to_user_out(user, profile: UserProfile | None) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        is_verified=user.is_verified,
        platform_role=user.platform_role,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
        profile=UserProfileOut(
            avatar_url=profile.avatar_url,
            job_title=profile.job_title,
            bio=profile.bio,
            timezone=profile.timezone,
            theme_preference=profile.theme_preference,
            preferred_provider=profile.preferred_provider,
            preferred_model=profile.preferred_model,
            memory_enabled=profile.memory_enabled,
            notification_preferences=profile.notification_preferences,
        )
        if profile
        else None,
    )


@router.get("/me", response_model=UserOut)
async def get_me(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    profile = (
        await db.execute(select(UserProfile).where(UserProfile.user_id == ctx.user.id))
    ).scalar_one_or_none()
    return _to_user_out(ctx.user, profile)


@router.patch("/me", response_model=UserOut)
async def update_me(
    payload: UserProfileUpdate,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    profile = (
        await db.execute(select(UserProfile).where(UserProfile.user_id == ctx.user.id))
    ).scalar_one_or_none()
    if profile is None:
        profile = UserProfile(user_id=ctx.user.id)
        db.add(profile)

    if payload.full_name is not None:
        ctx.user.full_name = payload.full_name.strip()
    for field in (
        "avatar_url",
        "job_title",
        "bio",
        "timezone",
        "theme_preference",
        "preferred_provider",
        "preferred_model",
        "memory_enabled",
        "notification_preferences",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    await record_audit_log(
        db,
        action="user.profile_updated",
        resource_type="user",
        resource_id=ctx.user.id,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
    )
    await db.commit()
    await db.refresh(ctx.user)
    await db.refresh(profile)
    return _to_user_out(ctx.user, profile)


@router.post("/me/change-password")
async def change_password(
    payload: PasswordChangeRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    if not verify_password(payload.current_password, ctx.user.hashed_password):
        raise NexoraException("Current password is incorrect", status_code=400)
    ctx.user.hashed_password = hash_password(payload.new_password)
    await record_audit_log(
        db,
        action="user.password_changed",
        resource_type="user",
        resource_id=ctx.user.id,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
    )
    await db.commit()
    return {"message": "Password updated successfully"}
