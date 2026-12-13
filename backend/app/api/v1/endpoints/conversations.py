"""Conversation CRUD and message history endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.dependencies.auth import AuthContext, get_auth_context
from app.models.intelligence import Conversation, Message
from app.schemas.intelligence import ConversationCreate, ConversationOut, MessageOut

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.get("", response_model=list[ConversationOut])
async def list_conversations(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[ConversationOut]:
    convs = (
        await db.execute(
            select(Conversation)
            .where(
                Conversation.organization_id == ctx.organization.id,
                Conversation.user_id == ctx.user.id,
                Conversation.is_archived.is_(False),
            )
            .order_by(Conversation.updated_at.desc())
        )
    ).scalars().all()

    counts_rows = (
        await db.execute(
            select(Message.conversation_id, func.count(Message.id))
            .where(Message.organization_id == ctx.organization.id)
            .group_by(Message.conversation_id)
        )
    ).all()
    counts = {cid: cnt for cid, cnt in counts_rows}

    return [
        ConversationOut(
            id=c.id,
            title=c.title,
            active_agent_slug=c.active_agent_slug,
            summary=c.summary,
            is_archived=c.is_archived,
            created_at=c.created_at,
            updated_at=c.updated_at,
            message_count=counts.get(c.id, 0),
        )
        for c in convs
    ]


@router.post("", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    payload: ConversationCreate,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ConversationOut:
    conv = Conversation(
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        title=(payload.title or "New Intelligence Session").strip(),
        active_agent_slug=payload.active_agent_slug,
    )
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return ConversationOut(
        id=conv.id,
        title=conv.title,
        active_agent_slug=conv.active_agent_slug,
        summary=conv.summary,
        is_archived=conv.is_archived,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=0,
    )


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
async def get_conversation_messages(
    conversation_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[MessageOut]:
    conv = (
        await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.organization_id == ctx.organization.id,
                Conversation.user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()
    if conv is None:
        raise NotFoundException("Conversation not found")

    msgs = (
        await db.execute(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.asc())
        )
    ).scalars().all()
    return [
        MessageOut(
            id=m.id,
            conversation_id=m.conversation_id,
            role=m.role,
            content=m.content,
            agent_slug=m.agent_slug,
            provider=m.provider,
            model=m.model,
            verification_status=m.verification_status,
            metadata=m.meta_data,
            token_count=m.token_count,
            created_at=m.created_at,
        )
        for m in msgs
    ]


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    conv = (
        await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.organization_id == ctx.organization.id,
                Conversation.user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()
    if conv is None:
        raise NotFoundException("Conversation not found")
    await db.delete(conv)
    await db.commit()
    return {"message": "Conversation deleted"}
