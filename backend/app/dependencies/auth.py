"""Authentication and RBAC authorization dependencies."""

from dataclasses import dataclass

from fastapi import Depends, Header, Query, WebSocket, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import decode_token
from app.models.user import Organization, OrganizationMembership, User

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthContext:
    user: User
    organization: Organization
    membership: OrganizationMembership
    session_id: str


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> tuple[User, dict]:
    if credentials is None or not credentials.credentials:
        raise UnauthorizedException("Missing authentication bearer token")
    try:
        payload = decode_token(credentials.credentials)
    except jwt.PyJWTError as exc:
        raise UnauthorizedException("Invalid or expired authentication token") from exc

    if payload.get("type") != "access":
        raise UnauthorizedException("Invalid token type")

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException("Malformed authentication token")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise UnauthorizedException("User account is inactive or not found")

    return user, payload


async def get_auth_context(
    user_and_payload: tuple[User, dict] = Depends(get_current_user),
    x_organization_id: str | None = Header(default=None, alias="X-Organization-Id"),
    db: AsyncSession = Depends(get_db),
) -> AuthContext:
    user, payload = user_and_payload
    target_org_id = x_organization_id or payload.get("org_id")

    query = (
        select(OrganizationMembership, Organization)
        .join(Organization, Organization.id == OrganizationMembership.organization_id)
        .where(OrganizationMembership.user_id == user.id)
    )
    if target_org_id:
        query = query.where(OrganizationMembership.organization_id == target_org_id)
    else:
        query = query.order_by(OrganizationMembership.is_default.desc())

    row = (await db.execute(query)).first()
    if row is None and target_org_id:
        raise ForbiddenException("You do not belong to the requested organization")
    if row is None:
        raise ForbiddenException("No active organization membership found")

    membership, organization = row
    return AuthContext(
        user=user,
        organization=organization,
        membership=membership,
        session_id=str(payload.get("sid", "")),
    )


def require_org_roles(*allowed_roles: str):
    """Dependency factory enforcing organization-level RBAC."""

    async def _check(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if ctx.user.platform_role == "platform_admin":
            return ctx
        if ctx.membership.role not in allowed_roles:
            raise ForbiddenException(
                f"Requires one of organization roles: {', '.join(allowed_roles)}"
            )
        return ctx

    return _check


async def require_platform_admin(
    ctx: AuthContext = Depends(get_auth_context),
) -> AuthContext:
    if ctx.user.platform_role != "platform_admin":
        raise ForbiddenException("Platform Administrator access required")
    return ctx


async def authenticate_websocket(
    websocket: WebSocket,
    token: str | None = Query(default=None),
    db: AsyncSession | None = None,
) -> AuthContext | None:
    """Authenticate WebSocket connection via query token or Authorization header."""
    raw_token = token
    if not raw_token:
        auth_header = websocket.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            raw_token = auth_header[7:].strip()

    if not raw_token or db is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None

    try:
        payload = decode_token(raw_token)
        if payload.get("type") != "access":
            raise ValueError("Invalid token type")
        user_id = payload.get("sub")
        org_id = payload.get("org_id")
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None or not user.is_active:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None

    query = (
        select(OrganizationMembership, Organization)
        .join(Organization, Organization.id == OrganizationMembership.organization_id)
        .where(OrganizationMembership.user_id == user.id)
    )
    if org_id:
        query = query.where(OrganizationMembership.organization_id == org_id)
    row = (await db.execute(query)).first()
    if row is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None

    membership, organization = row
    return AuthContext(
        user=user,
        organization=organization,
        membership=membership,
        session_id=str(payload.get("sid", "")),
    )
