"""Audit logging, notifications, and usage telemetry helpers."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.platform import AuditLog, Notification, UsageRecord
from app.services.ws_manager import ws_manager


async def record_audit_log(
    db: AsyncSession,
    *,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    organization_id: str | None = None,
    user_id: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    status: str = "success",
    details: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        user_agent=user_agent,
        status=status,
        details=details or {},
    )
    db.add(entry)
    return entry


async def create_notification(
    db: AsyncSession,
    *,
    organization_id: str,
    user_id: str,
    category: str,
    severity: str,
    title: str,
    message: str,
    link: str | None = None,
    emit_ws: bool = True,
) -> Notification:
    notif = Notification(
        organization_id=organization_id,
        user_id=user_id,
        category=category,
        severity=severity,
        title=title,
        message=message,
        link=link,
    )
    db.add(notif)
    await db.flush()
    if emit_ws:
        await ws_manager.emit_to_org(
            organization_id,
            "notification",
            {
                "id": notif.id,
                "category": notif.category,
                "severity": notif.severity,
                "title": notif.title,
                "message": notif.message,
                "link": notif.link,
                "is_read": notif.is_read,
                "created_at": notif.created_at,
            },
            target_user_id=user_id,
        )
    return notif


async def record_usage(
    db: AsyncSession,
    *,
    organization_id: str,
    user_id: str | None,
    event_type: str,
    provider: str | None = None,
    model: str | None = None,
    input_tokens: int = 0,
    output_tokens: int = 0,
) -> UsageRecord:
    total_tokens = max(0, input_tokens + output_tokens)
    estimated_cost = round((total_tokens / 1_000_000) * 0.35, 6)
    rec = UsageRecord(
        organization_id=organization_id,
        user_id=user_id,
        event_type=event_type,
        provider=provider,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        estimated_cost_usd=estimated_cost,
    )
    db.add(rec)
    return rec
