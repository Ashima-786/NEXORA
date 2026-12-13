"""Agent tasks lifecycle, execution tracking, approval checkpoints, and cancellation."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NexoraException, NotFoundException
from app.dependencies.auth import AuthContext, get_auth_context
from app.models.intelligence import AIAgent, AgentTask, TaskExecutionLog
from app.orchestration.intelligence_graph import run_intelligence_workflow
from app.schemas.intelligence import AgentTaskCreate, AgentTaskOut, TaskLogOut
from app.services.audit_service import create_notification

router = APIRouter(prefix="/tasks", tags=["Tasks"])


async def _serialize_task(db: AsyncSession, task: AgentTask) -> AgentTaskOut:
    logs = (
        await db.execute(
            select(TaskExecutionLog)
            .where(TaskExecutionLog.task_id == task.id)
            .order_by(TaskExecutionLog.created_at.asc())
        )
    ).scalars().all()
    return AgentTaskOut(
        id=task.id,
        title=task.title,
        objective=task.objective,
        workflow_mode=task.workflow_mode,
        status=task.status,
        current_stage=task.current_stage,
        requires_approval=task.requires_approval,
        approved_at=task.approved_at,
        plan_json=task.plan_json,
        result_json=task.result_json,
        verification_status=task.verification_status,
        error_message=task.error_message,
        started_at=task.started_at,
        completed_at=task.completed_at,
        created_at=task.created_at,
        logs=[
            TaskLogOut(
                id=l.id,
                agent_slug=l.agent_slug,
                stage=l.stage,
                level=l.level,
                message=l.message,
                payload=l.payload,
                created_at=l.created_at,
            )
            for l in logs
        ],
    )


@router.get("", response_model=list[AgentTaskOut])
async def list_tasks(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[AgentTaskOut]:
    tasks = (
        await db.execute(
            select(AgentTask)
            .where(AgentTask.organization_id == ctx.organization.id)
            .order_by(AgentTask.created_at.desc())
            .limit(40)
        )
    ).scalars().all()
    return [await _serialize_task(db, t) for t in tasks]


@router.post("", response_model=AgentTaskOut, status_code=status.HTTP_201_CREATED)
async def create_and_run_task(
    payload: AgentTaskCreate,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AgentTaskOut:
    agent_obj = None
    if payload.agent_slug:
        agent_obj = (
            await db.execute(select(AIAgent).where(AIAgent.slug == payload.agent_slug))
        ).scalar_one_or_none()

    task = AgentTask(
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        agent_id=agent_obj.id if agent_obj else None,
        title=payload.title.strip(),
        objective=payload.objective.strip(),
        workflow_mode=payload.workflow_mode,
        requires_approval=payload.requires_approval,
    )
    db.add(task)
    await db.flush()

    final_state = await run_intelligence_workflow(
        db,
        task=task,
        prompt=payload.objective,
        requested_agent_slug=payload.agent_slug,
        workflow_mode=payload.workflow_mode,
    )
    task.result_json = {
        **task.result_json,
        "final_response": final_state["final_response"],
    }
    await create_notification(
        db,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        category="agent",
        severity="warning" if task.status == "awaiting_approval" else "success",
        title=f"Task {task.status.replace('_', ' ').title()}: {task.title[:60]}",
        message=f"Stage: {task.current_stage} | Verification: {task.verification_status}",
        link="/agents",
    )
    await db.commit()
    await db.refresh(task)
    return await _serialize_task(db, task)


@router.get("/{task_id}", response_model=AgentTaskOut)
async def get_task(
    task_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AgentTaskOut:
    task = (
        await db.execute(
            select(AgentTask).where(
                AgentTask.id == task_id,
                AgentTask.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if task is None:
        raise NotFoundException("Task not found")
    return await _serialize_task(db, task)


@router.post("/{task_id}/approve", response_model=AgentTaskOut)
async def approve_task(
    task_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AgentTaskOut:
    task = (
        await db.execute(
            select(AgentTask).where(
                AgentTask.id == task_id,
                AgentTask.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if task is None:
        raise NotFoundException("Task not found")
    if task.status != "awaiting_approval":
        raise NexoraException("Task is not awaiting approval", status_code=400)

    task.approved_at = datetime.now(timezone.utc)
    final_state = await run_intelligence_workflow(
        db,
        task=task,
        prompt=task.objective,
        workflow_mode=task.workflow_mode,
        approved=True,
    )
    task.result_json = {
        **task.result_json,
        "final_response": final_state["final_response"],
    }
    await db.commit()
    await db.refresh(task)
    return await _serialize_task(db, task)


@router.post("/{task_id}/cancel", response_model=AgentTaskOut)
async def cancel_task(
    task_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AgentTaskOut:
    task = (
        await db.execute(
            select(AgentTask).where(
                AgentTask.id == task_id,
                AgentTask.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if task is None:
        raise NotFoundException("Task not found")
    if task.status in {"completed", "cancelled"}:
        raise NexoraException(f"Task is already {task.status}", status_code=400)

    task.status = "cancelled"
    task.completed_at = datetime.now(timezone.utc)
    db.add(
        TaskExecutionLog(
            task_id=task.id,
            organization_id=ctx.organization.id,
            stage=task.current_stage,
            level="warning",
            message="Task cancelled by user.",
        )
    )
    await db.commit()
    await db.refresh(task)
    return await _serialize_task(db, task)
