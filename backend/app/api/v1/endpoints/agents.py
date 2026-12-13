"""AI Agents directory, configuration, permissions, and execution history endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.dependencies.auth import AuthContext, get_auth_context, require_org_roles
from app.models.intelligence import AIAgent, AgentConfiguration, AgentTask
from app.schemas.intelligence import AgentConfigUpdate, AgentOut, AgentTaskOut, TaskLogOut
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/agents", tags=["Agents"])


@router.get("", response_model=list[AgentOut])
async def list_agents(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[AgentOut]:
    agents = (await db.execute(select(AIAgent).order_by(AIAgent.name.asc()))).scalars().all()
    configs = (
        await db.execute(
            select(AgentConfiguration).where(
                AgentConfiguration.organization_id == ctx.organization.id
            )
        )
    ).scalars().all()
    cfg_map = {c.agent_id: c for c in configs}

    task_stats = (
        await db.execute(
            select(
                AgentTask.agent_id,
                AgentTask.status,
                func.count(AgentTask.id),
            )
            .where(AgentTask.organization_id == ctx.organization.id)
            .group_by(AgentTask.agent_id, AgentTask.status)
        )
    ).all()

    total_by_agent: dict[str, int] = {}
    completed_by_agent: dict[str, int] = {}
    running_agents: set[str] = set()
    for aid, st, cnt in task_stats:
        if not aid:
            continue
        total_by_agent[aid] = total_by_agent.get(aid, 0) + cnt
        if st == "completed":
            completed_by_agent[aid] = completed_by_agent.get(aid, 0) + cnt
        if st == "running":
            running_agents.add(aid)

    out: list[AgentOut] = []
    for a in agents:
        cfg = cfg_map.get(a.id)
        out.append(
            AgentOut(
                id=a.id,
                slug=a.slug,
                name=a.name,
                category=a.category,
                description=a.description,
                capabilities=a.capabilities,
                permissions=cfg.permissions if cfg and cfg.permissions else a.default_permissions,
                is_enabled=cfg.is_enabled if cfg else True,
                preferred_provider=cfg.preferred_provider if cfg else None,
                preferred_model=cfg.preferred_model if cfg else None,
                temperature=cfg.temperature if cfg else "0.3",
                max_steps=cfg.max_steps if cfg else 6,
                custom_instructions=cfg.custom_instructions if cfg else None,
                current_status="running" if a.id in running_agents else "idle",
                task_count=total_by_agent.get(a.id, 0),
                completed_count=completed_by_agent.get(a.id, 0),
            )
        )
    return out


@router.get("/{slug}/history", response_model=list[AgentTaskOut])
async def get_agent_history(
    slug: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[AgentTaskOut]:
    agent = (await db.execute(select(AIAgent).where(AIAgent.slug == slug))).scalar_one_or_none()
    if agent is None:
        raise NotFoundException("Agent not found")

    tasks = (
        await db.execute(
            select(AgentTask)
            .where(
                AgentTask.organization_id == ctx.organization.id,
                AgentTask.agent_id == agent.id,
            )
            .order_by(AgentTask.created_at.desc())
            .limit(25)
        )
    ).scalars().all()

    return [
        AgentTaskOut(
            id=t.id,
            title=t.title,
            objective=t.objective,
            workflow_mode=t.workflow_mode,
            status=t.status,
            current_stage=t.current_stage,
            requires_approval=t.requires_approval,
            approved_at=t.approved_at,
            plan_json=t.plan_json,
            result_json=t.result_json,
            verification_status=t.verification_status,
            error_message=t.error_message,
            started_at=t.started_at,
            completed_at=t.completed_at,
            created_at=t.created_at,
            logs=[],
        )
        for t in tasks
    ]


@router.patch("/{slug}/config", response_model=AgentOut)
async def update_agent_config(
    slug: str,
    payload: AgentConfigUpdate,
    ctx: AuthContext = Depends(require_org_roles("org_owner", "org_admin")),
    db: AsyncSession = Depends(get_db),
) -> AgentOut:
    agent = (await db.execute(select(AIAgent).where(AIAgent.slug == slug))).scalar_one_or_none()
    if agent is None:
        raise NotFoundException("Agent not found")

    cfg = (
        await db.execute(
            select(AgentConfiguration).where(
                AgentConfiguration.organization_id == ctx.organization.id,
                AgentConfiguration.agent_id == agent.id,
            )
        )
    ).scalar_one_or_none()
    if cfg is None:
        cfg = AgentConfiguration(
            organization_id=ctx.organization.id,
            agent_id=agent.id,
            permissions=agent.default_permissions,
        )
        db.add(cfg)

    for field in (
        "is_enabled",
        "preferred_provider",
        "preferred_model",
        "temperature",
        "max_steps",
        "permissions",
        "custom_instructions",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(cfg, field, val)

    await record_audit_log(
        db,
        action="agent.config_updated",
        resource_type="ai_agent",
        resource_id=agent.id,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        details={"slug": slug},
    )
    await db.commit()

    all_agents = await list_agents(ctx=ctx, db=db)
    for item in all_agents:
        if item.slug == slug:
            return item
    raise NotFoundException("Agent not found")
