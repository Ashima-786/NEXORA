"""Organization management and RBAC membership endpoints."""

import re
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NexoraException, NotFoundException
from app.dependencies.auth import AuthContext, get_auth_context, require_org_roles
from app.models.platform import Subscription
from app.models.user import Organization, OrganizationMembership, User
from app.schemas.user import (
    InviteMemberRequest,
    MemberRoleUpdate,
    OrganizationCreate,
    OrganizationMemberOut,
    OrganizationOut,
    OrganizationUpdate,
)
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.get("", response_model=list[OrganizationOut])
async def list_my_organizations(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[OrganizationOut]:
    rows = (
        await db.execute(
            select(Organization, OrganizationMembership)
            .join(
                OrganizationMembership,
                OrganizationMembership.organization_id == Organization.id,
            )
            .where(OrganizationMembership.user_id == ctx.user.id)
        )
    ).all()
    return [
        OrganizationOut(
            id=org.id,
            name=org.name,
            slug=org.slug,
            description=org.description,
            owner_id=org.owner_id,
            role=mem.role,
            settings=org.settings,
            created_at=org.created_at,
        )
        for org, mem in rows
    ]


@router.post("", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
async def create_organization(
    payload: OrganizationCreate,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> OrganizationOut:
    slug_base = re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-") or "org"
    org = Organization(
        name=payload.name.strip(),
        slug=f"{slug_base[:48]}-{uuid.uuid4().hex[:6]}",
        description=payload.description,
        owner_id=ctx.user.id,
    )
    db.add(org)
    await db.flush()

    mem = OrganizationMembership(
        user_id=ctx.user.id,
        organization_id=org.id,
        role="org_owner",
        is_default=False,
    )
    db.add(mem)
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
    await record_audit_log(
        db,
        action="organization.created",
        resource_type="organization",
        resource_id=org.id,
        organization_id=org.id,
        user_id=ctx.user.id,
    )
    await db.commit()
    return OrganizationOut(
        id=org.id,
        name=org.name,
        slug=org.slug,
        description=org.description,
        owner_id=org.owner_id,
        role=mem.role,
        settings=org.settings,
        created_at=org.created_at,
    )


@router.patch("/current", response_model=OrganizationOut)
async def update_current_organization(
    payload: OrganizationUpdate,
    ctx: AuthContext = Depends(require_org_roles("org_owner", "org_admin")),
    db: AsyncSession = Depends(get_db),
) -> OrganizationOut:
    if payload.name is not None:
        ctx.organization.name = payload.name.strip()
    if payload.description is not None:
        ctx.organization.description = payload.description
    if payload.settings is not None:
        ctx.organization.settings = {**ctx.organization.settings, **payload.settings}

    await record_audit_log(
        db,
        action="organization.updated",
        resource_type="organization",
        resource_id=ctx.organization.id,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
    )
    await db.commit()
    return OrganizationOut(
        id=ctx.organization.id,
        name=ctx.organization.name,
        slug=ctx.organization.slug,
        description=ctx.organization.description,
        owner_id=ctx.organization.owner_id,
        role=ctx.membership.role,
        settings=ctx.organization.settings,
        created_at=ctx.organization.created_at,
    )


@router.get("/current/members", response_model=list[OrganizationMemberOut])
async def list_members(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[OrganizationMemberOut]:
    rows = (
        await db.execute(
            select(OrganizationMembership, User)
            .join(User, User.id == OrganizationMembership.user_id)
            .where(OrganizationMembership.organization_id == ctx.organization.id)
        )
    ).all()
    return [
        OrganizationMemberOut(
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=mem.role,
            joined_at=mem.created_at,
        )
        for mem, user in rows
    ]


@router.post("/current/members", response_model=OrganizationMemberOut, status_code=status.HTTP_201_CREATED)
async def add_member(
    payload: InviteMemberRequest,
    ctx: AuthContext = Depends(require_org_roles("org_owner", "org_admin")),
    db: AsyncSession = Depends(get_db),
) -> OrganizationMemberOut:
    target = (
        await db.execute(select(User).where(User.email == payload.email.lower()))
    ).scalar_one_or_none()
    if target is None:
        raise NotFoundException("User with that email does not exist yet")

    existing = (
        await db.execute(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == ctx.organization.id,
                OrganizationMembership.user_id == target.id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise NexoraException("User is already a member of this organization", status_code=409)

    mem = OrganizationMembership(
        user_id=target.id,
        organization_id=ctx.organization.id,
        role=payload.role,
        is_default=False,
    )
    db.add(mem)
    await record_audit_log(
        db,
        action="organization.member_added",
        resource_type="user",
        resource_id=target.id,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        details={"role": payload.role},
    )
    await db.commit()
    return OrganizationMemberOut(
        user_id=target.id,
        email=target.email,
        full_name=target.full_name,
        role=mem.role,
        joined_at=mem.created_at,
    )


@router.patch("/current/members/{member_user_id}", response_model=OrganizationMemberOut)
async def update_member_role(
    member_user_id: str,
    payload: MemberRoleUpdate,
    ctx: AuthContext = Depends(require_org_roles("org_owner")),
    db: AsyncSession = Depends(get_db),
) -> OrganizationMemberOut:
    row = (
        await db.execute(
            select(OrganizationMembership, User)
            .join(User, User.id == OrganizationMembership.user_id)
            .where(
                OrganizationMembership.organization_id == ctx.organization.id,
                OrganizationMembership.user_id == member_user_id,
            )
        )
    ).first()
    if row is None:
        raise NotFoundException("Organization member not found")
    mem, user = row
    mem.role = payload.role
    await record_audit_log(
        db,
        action="organization.member_role_updated",
        resource_type="user",
        resource_id=member_user_id,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        details={"new_role": payload.role},
    )
    await db.commit()
    return OrganizationMemberOut(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=mem.role,
        joined_at=mem.created_at,
    )
