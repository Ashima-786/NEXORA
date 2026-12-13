"""Authentication, registration, token rotation, verification, and session service."""

import re
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import NexoraException, UnauthorizedException
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_secure_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.platform import Subscription
from app.models.user import (
    Organization,
    OrganizationMembership,
    RefreshToken,
    User,
    UserProfile,
    UserSecurityToken,
)
from app.schemas.auth import (
    ForgotPasswordResponse,
    LoginRequest,
    RegisterRequest,
    SessionOut,
    TokenResponse,
    UserSummary,
)
from app.services.audit_service import create_notification, record_audit_log

logger = get_logger(__name__)


def _slugify(value: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "workspace"
    return f"{base[:48]}-{uuid.uuid4().hex[:6]}"


async def _issue_token_pair(
    db: AsyncSession,
    *,
    user: User,
    org: Organization,
    membership: OrganizationMembership,
    session_id: str | None = None,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[str, str]:
    sid = session_id or str(uuid.uuid4())
    access_token = create_access_token(
        subject=user.id,
        org_id=org.id,
        role=membership.role,
        session_id=sid,
    )
    refresh_token, refresh_exp = create_refresh_token(
        subject=user.id,
        org_id=org.id,
        session_id=sid,
    )
    db.add(
        RefreshToken(
            user_id=user.id,
            organization_id=org.id,
            session_id=sid,
            token_hash=hash_token(refresh_token),
            user_agent=user_agent,
            ip_address=ip_address,
            expires_at=refresh_exp,
            last_used_at=datetime.now(timezone.utc),
        )
    )
    return access_token, refresh_token


def _build_user_summary(
    user: User, org: Organization, membership: OrganizationMembership
) -> UserSummary:
    return UserSummary(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_verified=user.is_verified,
        platform_role=user.platform_role,
        organization_id=org.id,
        organization_name=org.name,
        organization_role=membership.role,
    )


async def register_user(
    db: AsyncSession,
    payload: RegisterRequest,
    *,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> TokenResponse:
    existing = (
        await db.execute(select(User).where(User.email == payload.email.lower()))
    ).scalar_one_or_none()
    if existing is not None:
        raise NexoraException("An account with this email already exists", status_code=409, code="email_exists")

    user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        is_active=True,
        is_verified=False,
        platform_role="user",
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    await db.flush()

    db.add(UserProfile(user_id=user.id))

    org_name = (payload.organization_name or f"{payload.full_name.split()[0]}'s Workspace").strip()
    org = Organization(
        name=org_name,
        slug=_slugify(org_name),
        description="Primary NEXORA Autonomous Intelligence Workspace",
        owner_id=user.id,
    )
    db.add(org)
    await db.flush()

    membership = OrganizationMembership(
        user_id=user.id,
        organization_id=org.id,
        role="org_owner",
        is_default=True,
    )
    db.add(membership)

    now = datetime.now(timezone.utc)
    db.add(
        Subscription(
            organization_id=org.id,
            plan_tier="core",
            status="active",
            monthly_token_limit=500000,
            monthly_agent_runs_limit=1000,
            max_team_members=5,
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )
    )

    raw_verify_token = generate_secure_token(24)
    db.add(
        UserSecurityToken(
            user_id=user.id,
            purpose="email_verify",
            token_hash=hash_token(raw_verify_token),
            expires_at=now + timedelta(hours=24),
        )
    )
    logger.info("Email verification token issued for %s (dev preview available)", user.email)

    access_token, refresh_token = await _issue_token_pair(
        db,
        user=user,
        org=org,
        membership=membership,
        user_agent=user_agent,
        ip_address=ip_address,
    )

    await record_audit_log(
        db,
        action="auth.register",
        resource_type="user",
        resource_id=user.id,
        organization_id=org.id,
        user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    await create_notification(
        db,
        organization_id=org.id,
        user_id=user.id,
        category="system",
        severity="info",
        title="Welcome to NEXORA",
        message="Your workspace is initialized. Configure an AI provider in Settings to activate live multi-agent intelligence.",
        link="/settings",
        emit_ws=False,
    )

    await db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_build_user_summary(user, org, membership),
        verification_token_preview=raw_verify_token if settings.DEBUG else None,
    )


async def login_user(
    db: AsyncSession,
    payload: LoginRequest,
    *,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> TokenResponse:
    user = (
        await db.execute(select(User).where(User.email == payload.email.lower()))
    ).scalar_one_or_none()

    if user is None or not verify_password(payload.password, user.hashed_password):
        await record_audit_log(
            db,
            action="auth.login_failed",
            resource_type="user",
            user_id=user.id if user else None,
            ip_address=ip_address,
            user_agent=user_agent,
            status="failed",
            details={"email": payload.email.lower()},
        )
        if user is not None:
            row_org = (
                await db.execute(
                    select(OrganizationMembership.organization_id).where(
                        OrganizationMembership.user_id == user.id
                    )
                )
            ).first()
            if row_org:
                await create_notification(
                    db,
                    organization_id=row_org[0],
                    user_id=user.id,
                    category="security",
                    severity="warning",
                    title="Failed Sign-In Attempt",
                    message=f"A failed login attempt was recorded from {ip_address or 'unknown IP'}.",
                    link="/security",
                    emit_ws=False,
                )
        await db.commit()
        raise UnauthorizedException("Invalid email or password")

    if not user.is_active:
        raise UnauthorizedException("Account is disabled")

    row = (
        await db.execute(
            select(OrganizationMembership, Organization)
            .join(Organization, Organization.id == OrganizationMembership.organization_id)
            .where(OrganizationMembership.user_id == user.id)
            .order_by(OrganizationMembership.is_default.desc())
        )
    ).first()
    if row is None:
        raise NexoraException("No organization membership associated with this user", status_code=403)
    membership, org = row

    user.last_login_at = datetime.now(timezone.utc)
    access_token, refresh_token = await _issue_token_pair(
        db,
        user=user,
        org=org,
        membership=membership,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    await record_audit_log(
        db,
        action="auth.login",
        resource_type="user",
        resource_id=user.id,
        organization_id=org.id,
        user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    await db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_build_user_summary(user, org, membership),
    )


async def rotate_refresh_token(
    db: AsyncSession,
    raw_refresh_token: str,
    *,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> TokenResponse:
    try:
        payload = decode_token(raw_refresh_token)
    except Exception as exc:
        raise UnauthorizedException("Invalid or expired refresh token") from exc

    if payload.get("type") != "refresh":
        raise UnauthorizedException("Invalid token type")

    token_digest = hash_token(raw_refresh_token)
    stored = (
        await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_digest))
    ).scalar_one_or_none()

    if stored is None or stored.revoked_at is not None:
        if stored is not None:
            # Refresh token reuse detected -> revoke all tokens for this session
            await db.execute(
                update(RefreshToken)
                .where(RefreshToken.session_id == stored.session_id)
                .values(revoked_at=datetime.now(timezone.utc))
            )
            await db.commit()
        raise UnauthorizedException("Refresh token revoked or invalid")

    expires_at = stored.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise UnauthorizedException("Refresh token expired")

    user = (await db.execute(select(User).where(User.id == stored.user_id))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise UnauthorizedException("User not active")

    row = (
        await db.execute(
            select(OrganizationMembership, Organization)
            .join(Organization, Organization.id == OrganizationMembership.organization_id)
            .where(OrganizationMembership.user_id == user.id)
            .order_by(OrganizationMembership.is_default.desc())
        )
    ).first()
    if row is None:
        raise UnauthorizedException("Organization membership missing")
    membership, org = row

    stored.revoked_at = datetime.now(timezone.utc)
    access_token, new_refresh = await _issue_token_pair(
        db,
        user=user,
        org=org,
        membership=membership,
        session_id=stored.session_id,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    await db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_build_user_summary(user, org, membership),
    )


async def logout_user(
    db: AsyncSession,
    *,
    user_id: str,
    org_id: str,
    session_id: str,
    raw_refresh_token: str | None = None,
    revoke_all: bool = False,
) -> None:
    now = datetime.now(timezone.utc)
    if revoke_all:
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
    elif raw_refresh_token:
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.token_hash == hash_token(raw_refresh_token))
            .values(revoked_at=now)
        )
    else:
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.session_id == session_id)
            .values(revoked_at=now)
        )

    await record_audit_log(
        db,
        action="auth.logout",
        resource_type="session",
        resource_id=session_id,
        organization_id=org_id,
        user_id=user_id,
    )
    await db.commit()


async def request_password_reset(db: AsyncSession, email: str) -> ForgotPasswordResponse:
    user = (
        await db.execute(select(User).where(User.email == email.lower()))
    ).scalar_one_or_none()
    if user is None:
        return ForgotPasswordResponse(
            message="If an account exists for that email, a password reset link has been generated."
        )

    raw_token = generate_secure_token(24)
    db.add(
        UserSecurityToken(
            user_id=user.id,
            purpose="password_reset",
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )
    )
    await record_audit_log(
        db,
        action="auth.password_reset_requested",
        resource_type="user",
        resource_id=user.id,
        user_id=user.id,
    )
    await db.commit()
    return ForgotPasswordResponse(
        message="If an account exists for that email, a password reset link has been generated.",
        reset_token_preview=raw_token if settings.DEBUG else None,
    )


async def reset_password(db: AsyncSession, token: str, new_password: str) -> None:
    record = (
        await db.execute(
            select(UserSecurityToken).where(
                UserSecurityToken.token_hash == hash_token(token),
                UserSecurityToken.purpose == "password_reset",
                UserSecurityToken.consumed_at.is_(None),
            )
        )
    ).scalar_one_or_none()

    if record is None:
        raise NexoraException("Invalid or expired password reset token", status_code=400)

    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise NexoraException("Password reset token has expired", status_code=400)

    user = (await db.execute(select(User).where(User.id == record.user_id))).scalar_one()
    user.hashed_password = hash_password(new_password)
    record.consumed_at = datetime.now(timezone.utc)

    # Revoke all active refresh sessions after password reset
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await record_audit_log(
        db,
        action="auth.password_reset_completed",
        resource_type="user",
        resource_id=user.id,
        user_id=user.id,
    )
    await db.commit()


async def verify_email_token(db: AsyncSession, token: str) -> None:
    record = (
        await db.execute(
            select(UserSecurityToken).where(
                UserSecurityToken.token_hash == hash_token(token),
                UserSecurityToken.purpose == "email_verify",
                UserSecurityToken.consumed_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if record is None:
        raise NexoraException("Invalid or already used verification token", status_code=400)

    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise NexoraException("Verification token has expired", status_code=400)

    user = (await db.execute(select(User).where(User.id == record.user_id))).scalar_one()
    user.is_verified = True
    record.consumed_at = datetime.now(timezone.utc)
    await record_audit_log(
        db,
        action="auth.email_verified",
        resource_type="user",
        resource_id=user.id,
        user_id=user.id,
    )
    await db.commit()


async def list_active_sessions(
    db: AsyncSession, user_id: str, current_session_id: str
) -> list[SessionOut]:
    now = datetime.now(timezone.utc)
    rows = (
        await db.execute(
            select(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > now,
            )
            .order_by(RefreshToken.created_at.desc())
        )
    ).scalars().all()
    return [
        SessionOut(
            id=r.id,
            session_id=r.session_id,
            user_agent=r.user_agent,
            ip_address=r.ip_address,
            created_at=r.created_at,
            last_used_at=r.last_used_at,
            expires_at=r.expires_at,
            is_current=(r.session_id == current_session_id),
        )
        for r in rows
    ]
