"""Security Center & AI provider credential management endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies.auth import AuthContext, get_auth_context, require_org_roles
from app.integrations.ai_providers import (
    check_provider_health,
    list_provider_configs,
    upsert_provider_config,
)
from app.models.platform import AuditLog, Notification
from app.schemas.automation import (
    ProviderConfigOut,
    ProviderConfigUpsert,
    ProviderHealthOut,
)
from app.schemas.platform import AuditLogOut, NotificationOut
from app.services import auth_service
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/security", tags=["Security & Providers"])


@router.get("/providers", response_model=list[ProviderConfigOut])
async def get_providers(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[ProviderConfigOut]:
    return await list_provider_configs(db, ctx.organization.id)


@router.put("/providers", response_model=ProviderConfigOut)
async def configure_provider(
    payload: ProviderConfigUpsert,
    ctx: AuthContext = Depends(require_org_roles("org_owner", "org_admin")),
    db: AsyncSession = Depends(get_db),
) -> ProviderConfigOut:
    result = await upsert_provider_config(
        db,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        payload=payload,
    )
    await record_audit_log(
        db,
        action="security.provider_configured",
        resource_type="connected_integration",
        resource_id=result.id,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        details={"provider": payload.provider_name, "is_default": payload.is_default},
    )
    await db.commit()
    return result


@router.post("/providers/{provider_name}/health", response_model=ProviderHealthOut)
async def test_provider_health(
    provider_name: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ProviderHealthOut:
    return await check_provider_health(db, ctx.organization.id, provider_name)


@router.get("/audit-logs", response_model=list[AuditLogOut])
async def list_audit_logs(
    limit: int = 50,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[AuditLogOut]:
    rows = (
        await db.execute(
            select(AuditLog)
            .where(AuditLog.organization_id == ctx.organization.id)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
    ).scalars().all()
    return [
        AuditLogOut(
            id=r.id,
            user_id=r.user_id,
            action=r.action,
            resource_type=r.resource_type,
            resource_id=r.resource_id,
            ip_address=r.ip_address,
            status=r.status,
            details=r.details,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/overview")
async def get_security_overview(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict:
    sessions = await auth_service.list_active_sessions(db, ctx.user.id, ctx.session_id)
    providers = await list_provider_configs(db, ctx.organization.id)
    audit_logs = await list_audit_logs(limit=25, ctx=ctx, db=db)

    login_history = [a for a in audit_logs if a.action.startswith("auth.")]
    sec_notifs = (
        await db.execute(
            select(Notification)
            .where(
                Notification.organization_id == ctx.organization.id,
                Notification.user_id == ctx.user.id,
                Notification.category == "security",
            )
            .order_by(Notification.created_at.desc())
            .limit(15)
        )
    ).scalars().all()

    return {
        "user_role": ctx.membership.role,
        "platform_role": ctx.user.platform_role,
        "email_verified": ctx.user.is_verified,
        "active_sessions": [s.model_dump() for s in sessions],
        "providers": [p.model_dump() for p in providers],
        "login_history": [l.model_dump() for l in login_history],
        "audit_logs": [a.model_dump() for a in audit_logs],
        "security_notifications": [
            NotificationOut(
                id=n.id,
                category=n.category,
                severity=n.severity,
                title=n.title,
                message=n.message,
                link=n.link,
                is_read=n.is_read,
                created_at=n.created_at,
            ).model_dump()
            for n in sec_notifs
        ],
    }
