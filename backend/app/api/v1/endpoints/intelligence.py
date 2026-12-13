"""Central NEXORA Intelligence API (LangGraph orchestration + SSE streaming)."""

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.dependencies.auth import AuthContext, get_auth_context
from app.integrations.ai_providers import stream_ai_tokens
from app.models.intelligence import AIAgent, AgentTask, Conversation, Message
from app.orchestration.intelligence_graph import run_intelligence_workflow
from app.schemas.intelligence import (
    IntelligenceRequest,
    IntelligenceResponse,
    MessageOut,
)

router = APIRouter(prefix="/intelligence", tags=["Intelligence"])


async def _get_or_create_conversation(
    db: AsyncSession,
    ctx: AuthContext,
    conversation_id: str | None,
    prompt: str,
    agent_slug: str | None,
) -> Conversation:
    if conversation_id:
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
        return conv

    title = prompt.strip()[:72] + ("..." if len(prompt.strip()) > 72 else "")
    conv = Conversation(
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        title=title or "NEXORA Intelligence Session",
        active_agent_slug=agent_slug,
    )
    db.add(conv)
    await db.flush()
    return conv


@router.post("/execute", response_model=IntelligenceResponse)
async def execute_intelligence(
    payload: IntelligenceRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> IntelligenceResponse:
    conv = await _get_or_create_conversation(
        db, ctx, payload.conversation_id, payload.prompt, payload.agent_slug
    )

    recent_msgs = (
        await db.execute(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.desc())
            .limit(10)
        )
    ).scalars().all()
    history = [{"role": m.role, "content": m.content} for m in reversed(recent_msgs)]

    user_msg = Message(
        conversation_id=conv.id,
        organization_id=ctx.organization.id,
        role="user",
        content=payload.prompt,
        agent_slug=payload.agent_slug,
        verification_status="verified",
    )
    db.add(user_msg)

    agent_obj = None
    if payload.agent_slug:
        agent_obj = (
            await db.execute(select(AIAgent).where(AIAgent.slug == payload.agent_slug))
        ).scalar_one_or_none()

    task = AgentTask(
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        conversation_id=conv.id,
        agent_id=agent_obj.id if agent_obj else None,
        title=payload.prompt[:120],
        objective=payload.prompt,
        workflow_mode="sequential" if payload.workflow_mode == "auto" else payload.workflow_mode,
        requires_approval=payload.require_approval,
    )
    db.add(task)
    await db.flush()

    final_state = await run_intelligence_workflow(
        db,
        task=task,
        prompt=payload.prompt,
        requested_agent_slug=payload.agent_slug,
        workflow_mode=task.workflow_mode,
        preferred_provider=payload.provider,
        preferred_model=payload.model,
        history=history,
        attached_document_ids=payload.attached_document_ids,
    )

    assistant_msg = Message(
        conversation_id=conv.id,
        organization_id=ctx.organization.id,
        role="assistant",
        content=final_state["final_response"],
        agent_slug=final_state["selected_agents"][0] if final_state["selected_agents"] else None,
        provider=final_state["provider_used"],
        model=final_state["model_used"],
        verification_status=final_state["verification_status"],
        meta_data={
            "task_id": task.id,
            "agents_invoked": final_state["selected_agents"],
            "verification_notes": final_state["verification_notes"],
            "context_count": len(final_state["retrieved_context"]),
            "provider_configured": final_state["provider_configured"],
        },
        token_count=final_state["total_input_tokens"] + final_state["total_output_tokens"],
    )
    db.add(assistant_msg)
    await db.commit()
    await db.refresh(user_msg)
    await db.refresh(assistant_msg)

    return IntelligenceResponse(
        conversation_id=conv.id,
        task_id=task.id,
        user_message=MessageOut(
            id=user_msg.id,
            conversation_id=conv.id,
            role=user_msg.role,
            content=user_msg.content,
            agent_slug=user_msg.agent_slug,
            provider=user_msg.provider,
            model=user_msg.model,
            verification_status=user_msg.verification_status,
            metadata=user_msg.meta_data,
            token_count=user_msg.token_count,
            created_at=user_msg.created_at,
        ),
        assistant_message=MessageOut(
            id=assistant_msg.id,
            conversation_id=conv.id,
            role=assistant_msg.role,
            content=assistant_msg.content,
            agent_slug=assistant_msg.agent_slug,
            provider=assistant_msg.provider,
            model=assistant_msg.model,
            verification_status=assistant_msg.verification_status,
            metadata=assistant_msg.meta_data,
            token_count=assistant_msg.token_count,
            created_at=assistant_msg.created_at,
        ),
        workflow_stage=final_state["stage"],
        agents_invoked=final_state["selected_agents"],
        verification_status=final_state["verification_status"],
        verification_notes=final_state["verification_notes"],
        provider_configured=final_state["provider_configured"],
        provider=final_state["provider_used"],
        model=final_state["model_used"],
    )


@router.post("/stream")
async def stream_intelligence(
    payload: IntelligenceRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    conv = await _get_or_create_conversation(
        db, ctx, payload.conversation_id, payload.prompt, payload.agent_slug
    )
    user_msg = Message(
        conversation_id=conv.id,
        organization_id=ctx.organization.id,
        role="user",
        content=payload.prompt,
        agent_slug=payload.agent_slug,
        verification_status="verified",
    )
    db.add(user_msg)
    await db.commit()

    async def event_stream() -> AsyncIterator[str]:
        collected: list[str] = []
        yield f"data: {json.dumps({'type': 'meta', 'conversation_id': conv.id})}\n\n"
        async for chunk in stream_ai_tokens(
            db,
            organization_id=ctx.organization.id,
            system_prompt="You are NEXORA Autonomous Intelligence Ecosystem. Provide clear, verified, structured assistance.",
            user_prompt=payload.prompt,
            preferred_provider=payload.provider,
            preferred_model=payload.model,
        ):
            collected.append(chunk)
            yield f"data: {json.dumps({'type': 'token', 'content': chunk})}\n\n"

        full_text = "".join(collected)
        assistant_msg = Message(
            conversation_id=conv.id,
            organization_id=ctx.organization.id,
            role="assistant",
            content=full_text,
            agent_slug=payload.agent_slug or "personal",
            verification_status="partial",
        )
        db.add(assistant_msg)
        await db.commit()
        yield f"data: {json.dumps({'type': 'done', 'message_id': assistant_msg.id})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
