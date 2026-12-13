"""Organization subscription management endpoints."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies.auth import AuthContext, get_auth_context, require_org_roles
from app.models.platform import Subscription
from app.schemas.platform import SubscriptionOut, SubscriptionUpdate
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])

PLAN_LIMITS = {
    "core": {"tokens": 500_000, "runs": 1_000, "members": 5},
    "pro": {"tokens": 5_000_000, "runs": 15_000, "members": 25},
    "enterprise": {"tokens": 50_000_000, "runs": 250_000, "members": 500},
}


async def get_or_create_subscription(
    db: AsyncSession, organization_id: str
) -> Subscription:
    sub = (
        await db.execute(
            select(Subscription).where(Subscription.organization_id == organization_id)
        )
    ).scalar_one_or_none()
    if sub is None:
        now = datetime.now(timezone.utc)
        sub = Subscription(
            organization_id=organization_id,
            plan_tier="core",
            status="active",
            monthly_token_limit=500_000,
            monthly_agent_runs_limit=1_000,
            max_team_members=5,
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )
        db.add(sub)
        await db.commit()
        await db.refresh(sub)
    return sub


@router.get("/current", response_model=SubscriptionOut)
async def get_current_subscription(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionOut:
    sub = await get_or_create_subscription(db, ctx.organization.id)
    return SubscriptionOut(
        id=sub.id,
        plan_tier=sub.plan_tier,
        status=sub.status,
        monthly_token_limit=sub.monthly_token_limit,
        monthly_agent_runs_limit=sub.monthly_agent_runs_limit,
        max_team_members=sub.max_team_members,
        current_period_start=sub.current_period_start,
        current_period_end=sub.current_period_end,
    )


@router.put("/current", response_model=SubscriptionOut)
async def update_subscription(
    payload: SubscriptionUpdate,
    ctx: AuthContext = Depends(require_org_roles("org_owner", "org_admin")),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionOut:
    sub = await get_or_create_subscription(db, ctx.organization.id)
    limits = PLAN_LIMITS[payload.plan_tier]
    sub.plan_tier = payload.plan_tier
    sub.monthly_token_limit = limits["tokens"]
    sub.monthly_agent_runs_limit = limits["runs"]
    sub.max_team_members = limits["members"]
    await record_audit_log(
        db,
        action="subscription.tier_changed",
        resource_type="subscription",
        resource_id=sub.id,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        details={"plan_tier": payload.plan_tier},
    )
    await db.commit()
    await db.refresh(sub)
    return SubscriptionOut(
        id=sub.id,
        plan_tier=sub.plan_tier,
        status=sub.status,
        monthly_token_limit=sub.monthly_token_limit,
        monthly_agent_runs_limit=sub.monthly_agent_runs_limit,
        max_team_members=sub.max_team_members,
        current_period_start=sub.current_period_start,
        current_period_end=sub.current_period_end,
    )
