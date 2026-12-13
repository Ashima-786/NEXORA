"""Digital Memory Universe endpoints: CRUD, semantic search, and knowledge graph."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ForbiddenException, NotFoundException
from app.dependencies.auth import AuthContext, get_auth_context
from app.memory.embeddings import compute_embedding, cosine_similarity, search_memories
from app.models.memory import Memory
from app.schemas.memory import (
    GraphEdge,
    GraphNode,
    MemoryCreate,
    MemoryGraphResponse,
    MemoryOut,
    MemorySearchRequest,
    MemoryUpdate,
)

router = APIRouter(prefix="/memory", tags=["Memory"])


def _to_memory_out(m: Memory, similarity: float | None = None) -> MemoryOut:
    return MemoryOut(
        id=m.id,
        scope=m.scope,
        project_name=m.project_name,
        title=m.title,
        content=m.content,
        tags=m.tags,
        permissions=m.permissions,
        source_type=m.source_type,
        source_id=m.source_id,
        related_memory_ids=m.related_memory_ids,
        importance_score=m.importance_score,
        similarity=similarity,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


@router.get("", response_model=list[MemoryOut])
async def list_memories(
    scope: str | None = None,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[MemoryOut]:
    stmt = (
        select(Memory)
        .where(Memory.organization_id == ctx.organization.id)
        .order_by(Memory.updated_at.desc())
    )
    if scope:
        stmt = stmt.where(Memory.scope == scope)
    rows = (await db.execute(stmt)).scalars().all()
    visible = [
        m for m in rows if not (m.permissions == "private" and m.user_id != ctx.user.id)
    ]
    return [_to_memory_out(m) for m in visible]


@router.post("", response_model=MemoryOut, status_code=status.HTTP_201_CREATED)
async def create_memory(
    payload: MemoryCreate,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> MemoryOut:
    vec = compute_embedding(f"{payload.title}\n{payload.content}\n{' '.join(payload.tags)}")

    # Discover related existing memories within same org & permitted scope
    existing = (
        await db.execute(select(Memory).where(Memory.organization_id == ctx.organization.id))
    ).scalars().all()
    related_ids: list[str] = []
    for other in existing:
        if other.permissions == "private" and other.user_id != ctx.user.id:
            continue
        if cosine_similarity(vec, other.embedding) >= 0.25:
            related_ids.append(other.id)

    mem = Memory(
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        scope=payload.scope,
        project_name=payload.project_name,
        title=payload.title.strip(),
        content=payload.content.strip(),
        tags=payload.tags,
        permissions=payload.permissions,
        source_type="manual",
        related_memory_ids=related_ids[:8],
        embedding=vec,
        importance_score=payload.importance_score,
    )
    db.add(mem)
    await db.commit()
    await db.refresh(mem)
    return _to_memory_out(mem)


@router.post("/search", response_model=list[MemoryOut])
async def semantic_search_memories(
    payload: MemorySearchRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[MemoryOut]:
    hits = await search_memories(
        db,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        query=payload.query,
        scope=payload.scope,
        limit=payload.limit,
    )
    return [_to_memory_out(m, similarity=score) for m, score in hits]


@router.get("/graph", response_model=MemoryGraphResponse)
async def get_memory_graph(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> MemoryGraphResponse:
    rows = (
        await db.execute(
            select(Memory)
            .where(Memory.organization_id == ctx.organization.id)
            .order_by(Memory.updated_at.desc())
            .limit(60)
        )
    ).scalars().all()
    visible = [
        m for m in rows if not (m.permissions == "private" and m.user_id != ctx.user.id)
    ]

    nodes = [
        GraphNode(
            id=m.id,
            label=m.title,
            scope=m.scope,
            importance=m.importance_score,
        )
        for m in visible
    ]
    edges: list[GraphEdge] = []
    seen_pairs: set[tuple[str, str]] = set()
    for i, a in enumerate(visible):
        for j in range(i + 1, len(visible)):
            b = visible[j]
            sim = cosine_similarity(a.embedding, b.embedding)
            shared_tags = set(a.tags) & set(b.tags)
            if sim >= 0.22 or shared_tags or b.id in a.related_memory_ids:
                pair = (a.id, b.id)
                if pair not in seen_pairs:
                    seen_pairs.add(pair)
                    relation = (
                        f"shared:{next(iter(shared_tags))}"
                        if shared_tags
                        else "semantic_link"
                    )
                    edges.append(
                        GraphEdge(
                            source=a.id,
                            target=b.id,
                            weight=max(0.25, sim),
                            relation=relation,
                        )
                    )
    return MemoryGraphResponse(nodes=nodes, edges=edges)


@router.patch("/{memory_id}", response_model=MemoryOut)
async def update_memory(
    memory_id: str,
    payload: MemoryUpdate,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> MemoryOut:
    mem = (
        await db.execute(
            select(Memory).where(
                Memory.id == memory_id,
                Memory.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if mem is None:
        raise NotFoundException("Memory not found")
    if mem.user_id != ctx.user.id and ctx.membership.role not in {"org_owner", "org_admin"}:
        raise ForbiddenException("You cannot edit another member's memory")

    for field in ("scope", "project_name", "title", "content", "tags", "permissions", "importance_score"):
        val = getattr(payload, field)
        if val is not None:
            setattr(mem, field, val)
    mem.embedding = compute_embedding(f"{mem.title}\n{mem.content}\n{' '.join(mem.tags)}")
    await db.commit()
    await db.refresh(mem)
    return _to_memory_out(mem)


@router.delete("/{memory_id}")
async def delete_memory(
    memory_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    mem = (
        await db.execute(
            select(Memory).where(
                Memory.id == memory_id,
                Memory.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if mem is None:
        raise NotFoundException("Memory not found")
    if mem.user_id != ctx.user.id and ctx.membership.role not in {"org_owner", "org_admin"}:
        raise ForbiddenException("You cannot delete another member's memory")
    await db.delete(mem)
    await db.commit()
    return {"message": "Memory deleted"}
