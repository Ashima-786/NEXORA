"""Authentication endpoints: register, login, refresh, logout, reset, verify, sessions."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies.auth import AuthContext, get_auth_context
from app.models.user import RefreshToken
from app.schemas.auth import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    SessionOut,
    TokenResponse,
    VerifyEmailRequest,
)
from app.services import auth_service
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    ua = request.headers.get("user-agent")
    ip = request.client.host if request.client else None
    return ua, ip


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    ua, ip = _client_meta(request)
    return await auth_service.register_user(db, payload, user_agent=ua, ip_address=ip)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    ua, ip = _client_meta(request)
    return await auth_service.login_user(db, payload, user_agent=ua, ip_address=ip)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(
    payload: RefreshRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    ua, ip = _client_meta(request)
    return await auth_service.rotate_refresh_token(
        db, payload.refresh_token, user_agent=ua, ip_address=ip
    )


@router.post("/logout")
async def logout(
    payload: LogoutRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    await auth_service.logout_user(
        db,
        user_id=ctx.user.id,
        org_id=ctx.organization.id,
        session_id=ctx.session_id,
        raw_refresh_token=payload.refresh_token,
        revoke_all=payload.revoke_all_sessions,
    )
    return {"message": "Logged out successfully"}


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> ForgotPasswordResponse:
    return await auth_service.request_password_reset(db, payload.email)


@router.post("/reset-password")
async def reset_password(
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    await auth_service.reset_password(db, payload.token, payload.new_password)
    return {"message": "Password reset successfully"}


@router.post("/verify-email")
async def verify_email(
    payload: VerifyEmailRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    await auth_service.verify_email_token(db, payload.token)
    return {"message": "Email verified successfully"}


@router.get("/sessions", response_model=list[SessionOut])
async def get_sessions(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[SessionOut]:
    return await auth_service.list_active_sessions(db, ctx.user.id, ctx.session_id)


@router.delete("/sessions/{session_id}")
async def revoke_session(
    session_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == ctx.user.id,
            RefreshToken.session_id == session_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await record_audit_log(
        db,
        action="auth.session_revoked",
        resource_type="session",
        resource_id=session_id,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
    )
    await db.commit()
    return {"message": "Session revoked"}
