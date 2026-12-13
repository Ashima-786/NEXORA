"""Usage telemetry and unified Dashboard Command Center overview endpoints."""

from collections import defaultdict
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.subscriptions import get_or_create_subscription
from app.core.database import get_db
from app.dependencies.auth import AuthContext, get_auth_context
from app.integrations.ai_providers import list_provider_configs
from app.models.automation import AutomationWorkflow
from app.models.intelligence import AIAgent, AgentTask, Conversation
from app.models.lab import Simulation
from app.models.memory import KnowledgeDocument, Memory
from app.models.platform import Notification, UsageRecord
from app.schemas.platform import DashboardOverviewOut, NotificationOut, UsageSummaryOut

router = APIRouter(tags=["Usage & Dashboard"])


async def _compute_usage_summary(
    db: AsyncSession, organization_id: str
) -> UsageSummaryOut:
    sub = await get_or_create_subscription(db, organization_id)
    records = (
        await db.execute(
            select(UsageRecord)
            .where(UsageRecord.organization_id == organization_id)
            .order_by(UsageRecord.created_at.asc())
        )
    ).scalars().all()

    total_tokens = sum(r.total_tokens for r in records)
    input_tokens = sum(r.input_tokens for r in records)
    output_tokens = sum(r.output_tokens for r in records)
    cost = round(sum(r.estimated_cost_usd for r in records), 4)

    by_event: dict[str, int] = defaultdict(int)
    by_provider: dict[str, int] = defaultdict(int)
    by_day: dict[str, int] = defaultdict(int)

    for r in records:
        by_event[r.event_type] += r.total_tokens
        if r.provider:
            by_provider[r.provider] += r.total_tokens
        day_key = r.created_at.strftime("%Y-%m-%d")
        by_day[day_key] += r.total_tokens

    runs_count = (
        await db.execute(
            select(func.count(AgentTask.id)).where(
                AgentTask.organization_id == organization_id
            )
        )
    ).scalar() or 0

    return UsageSummaryOut(
        total_tokens=total_tokens,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        estimated_cost_usd=cost,
        agent_runs_count=runs_count,
        monthly_token_limit=sub.monthly_token_limit,
        monthly_agent_runs_limit=sub.monthly_agent_runs_limit,
        by_event_type=dict(by_event),
        by_provider=dict(by_provider),
        daily_series=[{"date": k, "tokens": v} for k, v in sorted(by_day.items())[-14:]],
    )


@router.get("/usage/summary", response_model=UsageSummaryOut)
async def get_usage_summary(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> UsageSummaryOut:
    return await _compute_usage_summary(db, ctx.organization.id)


@router.get("/dashboard/overview", response_model=DashboardOverviewOut)
async def get_dashboard_overview(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> DashboardOverviewOut:
    org_id = ctx.organization.id
    hour = datetime.now(timezone.utc).hour
    greeting = (
        "Good morning"
        if hour < 12
        else ("Good afternoon" if hour < 18 else "Good evening")
    )

    active_tasks_count = (
        await db.execute(
            select(func.count(AgentTask.id)).where(
                AgentTask.organization_id == org_id,
                AgentTask.status.in_(["pending", "running", "awaiting_approval"]),
            )
        )
    ).scalar() or 0
    completed_tasks_count = (
        await db.execute(
            select(func.count(AgentTask.id)).where(
                AgentTask.organization_id == org_id,
                AgentTask.status == "completed",
            )
        )
    ).scalar() or 0
    conversations_count = (
        await db.execute(
            select(func.count(Conversation.id)).where(
                Conversation.organization_id == org_id,
                Conversation.user_id == ctx.user.id,
            )
        )
    ).scalar() or 0
    memories_count = (
        await db.execute(
            select(func.count(Memory.id)).where(Memory.organization_id == org_id)
        )
    ).scalar() or 0
    documents_count = (
        await db.execute(
            select(func.count(KnowledgeDocument.id)).where(
                KnowledgeDocument.organization_id == org_id
            )
        )
    ).scalar() or 0
    simulations_count = (
        await db.execute(
            select(func.count(Simulation.id)).where(Simulation.organization_id == org_id)
        )
    ).scalar() or 0
    workflows_count = (
        await db.execute(
            select(func.count(AutomationWorkflow.id)).where(
                AutomationWorkflow.organization_id == org_id
            )
        )
    ).scalar() or 0
    unread_notifs_count = (
        await db.execute(
            select(func.count(Notification.id)).where(
                Notification.organization_id == org_id,
                Notification.user_id == ctx.user.id,
                Notification.is_read.is_(False),
            )
        )
    ).scalar() or 0

    recent_tasks = (
        await db.execute(
            select(AgentTask)
            .where(AgentTask.organization_id == org_id)
            .order_by(AgentTask.created_at.desc())
            .limit(6)
        )
    ).scalars().all()
    recent_convs = (
        await db.execute(
            select(Conversation)
            .where(
                Conversation.organization_id == org_id,
                Conversation.user_id == ctx.user.id,
            )
            .order_by(Conversation.updated_at.desc())
            .limit(5)
        )
    ).scalars().all()
    agents = (await db.execute(select(AIAgent).order_by(AIAgent.name.asc()))).scalars().all()
    agent_task_counts = (
        await db.execute(
            select(AgentTask.agent_id, func.count(AgentTask.id))
            .where(AgentTask.organization_id == org_id)
            .group_by(AgentTask.agent_id)
        )
    ).all()
    count_map = {aid: cnt for aid, cnt in agent_task_counts if aid}

    notifs = (
        await db.execute(
            select(Notification)
            .where(
                Notification.organization_id == org_id,
                Notification.user_id == ctx.user.id,
            )
            .order_by(Notification.created_at.desc())
            .limit(6)
        )
    ).scalars().all()

    providers = await list_provider_configs(db, org_id)
    configured_providers_count = sum(1 for p in providers if p.is_configured)
    usage_summary = await _compute_usage_summary(db, org_id)

    return DashboardOverviewOut(
        greeting=greeting,
        user_name=ctx.user.full_name,
        organization_name=ctx.organization.name,
        active_tasks_count=active_tasks_count,
        completed_tasks_count=completed_tasks_count,
        conversations_count=conversations_count,
        memories_count=memories_count,
        documents_count=documents_count,
        simulations_count=simulations_count,
        workflows_count=workflows_count,
        unread_notifications_count=unread_notifs_count,
        configured_providers_count=configured_providers_count,
        recent_tasks=[
            {
                "id": t.id,
                "title": t.title,
                "status": t.status,
                "current_stage": t.current_stage,
                "verification_status": t.verification_status,
                "created_at": t.created_at.isoformat(),
            }
            for t in recent_tasks
        ],
        recent_conversations=[
            {
                "id": c.id,
                "title": c.title,
                "active_agent_slug": c.active_agent_slug,
                "updated_at": c.updated_at.isoformat(),
            }
            for c in recent_convs
        ],
        agent_activity=[
            {
                "slug": a.slug,
                "name": a.name,
                "category": a.category,
                "task_count": count_map.get(a.id, 0),
                "status": "idle",
            }
            for a in agents
        ],
        usage_summary=usage_summary,
        notifications=[
            NotificationOut(
                id=n.id,
                category=n.category,
                severity=n.severity,
                title=n.title,
                message=n.message,
                link=n.link,
                is_read=n.is_read,
                created_at=n.created_at,
            )
            for n in notifs
        ],
    )
