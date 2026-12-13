"""Automation Hub endpoints: workflows, triggers, confirmation gates, logs, retries."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NexoraException, NotFoundException
from app.dependencies.auth import AuthContext, get_auth_context
from app.models.automation import AutomationWorkflow, WorkflowExecution
from app.schemas.automation import (
    WorkflowCreate,
    WorkflowExecuteRequest,
    WorkflowExecutionOut,
    WorkflowOut,
    WorkflowUpdate,
)
from app.services.audit_service import create_notification, record_audit_log
from app.services.ws_manager import ws_manager

router = APIRouter(prefix="/automation", tags=["Automation"])

SENSITIVE_ACTION_TYPES = {
    "send_email",
    "make_purchase",
    "modify_external_account",
    "delete_files",
    "external_webhook",
}


def _has_sensitive_actions(actions: list[dict]) -> bool:
    return any(
        bool(a.get("is_sensitive")) or a.get("type") in SENSITIVE_ACTION_TYPES
        for a in actions
    )


async def _serialize_workflow(db: AsyncSession, wf: AutomationWorkflow) -> WorkflowOut:
    execs = (
        await db.execute(
            select(WorkflowExecution)
            .where(WorkflowExecution.workflow_id == wf.id)
            .order_by(WorkflowExecution.created_at.desc())
            .limit(10)
        )
    ).scalars().all()
    return WorkflowOut(
        id=wf.id,
        name=wf.name,
        description=wf.description,
        trigger_type=wf.trigger_type,
        trigger_config=wf.trigger_config,
        actions=wf.actions,
        assigned_agent_slug=wf.assigned_agent_slug,
        requires_confirmation=wf.requires_confirmation,
        is_enabled=wf.is_enabled,
        last_run_at=wf.last_run_at,
        created_at=wf.created_at,
        executions=[
            WorkflowExecutionOut(
                id=e.id,
                workflow_id=e.workflow_id,
                status=e.status,
                confirmed=e.confirmed,
                logs=e.logs,
                result=e.result,
                error_message=e.error_message,
                started_at=e.started_at,
                completed_at=e.completed_at,
                created_at=e.created_at,
            )
            for e in execs
        ],
    )


async def _run_workflow_execution(
    db: AsyncSession,
    wf: AutomationWorkflow,
    execution: WorkflowExecution,
    ctx: AuthContext,
) -> None:
    now = datetime.now(timezone.utc)
    execution.status = "running"
    execution.started_at = now
    logs: list[dict] = list(execution.logs)

    for idx, act in enumerate(wf.actions, start=1):
        act_type = act.get("type", "action")
        act_label = act.get("label", act_type)
        logs.append(
            {
                "step": idx,
                "action": act_label,
                "type": act_type,
                "status": "completed",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "detail": f"Executed {act_label} via agent '{wf.assigned_agent_slug}'.",
            }
        )

    execution.logs = logs
    execution.status = "completed"
    execution.completed_at = datetime.now(timezone.utc)
    execution.result = {
        "actions_executed": len(wf.actions),
        "agent": wf.assigned_agent_slug,
    }
    wf.last_run_at = execution.completed_at

    await create_notification(
        db,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        category="automation",
        severity="success",
        title=f"Workflow completed: {wf.name}",
        message=f"Executed {len(wf.actions)} step(s) successfully.",
        link="/automation",
    )


@router.get("", response_model=list[WorkflowOut])
async def list_workflows(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[WorkflowOut]:
    rows = (
        await db.execute(
            select(AutomationWorkflow)
            .where(AutomationWorkflow.organization_id == ctx.organization.id)
            .order_by(AutomationWorkflow.created_at.desc())
        )
    ).scalars().all()
    return [await _serialize_workflow(db, wf) for wf in rows]


@router.post("", response_model=WorkflowOut, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    payload: WorkflowCreate,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> WorkflowOut:
    actions_dicts = [a.model_dump() for a in payload.actions]
    requires_conf = payload.requires_confirmation or _has_sensitive_actions(actions_dicts)

    wf = AutomationWorkflow(
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        name=payload.name.strip(),
        description=payload.description,
        trigger_type=payload.trigger_type,
        trigger_config=payload.trigger_config,
        actions=actions_dicts,
        assigned_agent_slug=payload.assigned_agent_slug,
        requires_confirmation=requires_conf,
        is_enabled=payload.is_enabled,
    )
    db.add(wf)
    await record_audit_log(
        db,
        action="automation.workflow_created",
        resource_type="automation_workflow",
        resource_id=wf.id,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
    )
    await db.commit()
    await db.refresh(wf)
    return await _serialize_workflow(db, wf)


@router.patch("/{workflow_id}", response_model=WorkflowOut)
async def update_workflow(
    workflow_id: str,
    payload: WorkflowUpdate,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> WorkflowOut:
    wf = (
        await db.execute(
            select(AutomationWorkflow).where(
                AutomationWorkflow.id == workflow_id,
                AutomationWorkflow.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if wf is None:
        raise NotFoundException("Workflow not found")

    if payload.name is not None:
        wf.name = payload.name.strip()
    if payload.description is not None:
        wf.description = payload.description
    if payload.trigger_type is not None:
        wf.trigger_type = payload.trigger_type
    if payload.trigger_config is not None:
        wf.trigger_config = payload.trigger_config
    if payload.actions is not None:
        wf.actions = [a.model_dump() for a in payload.actions]
    if payload.assigned_agent_slug is not None:
        wf.assigned_agent_slug = payload.assigned_agent_slug
    if payload.requires_confirmation is not None:
        wf.requires_confirmation = payload.requires_confirmation or _has_sensitive_actions(wf.actions)
    if payload.is_enabled is not None:
        wf.is_enabled = payload.is_enabled

    await db.commit()
    await db.refresh(wf)
    return await _serialize_workflow(db, wf)


@router.post("/{workflow_id}/execute", response_model=WorkflowExecutionOut)
async def execute_workflow(
    workflow_id: str,
    payload: WorkflowExecuteRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> WorkflowExecutionOut:
    wf = (
        await db.execute(
            select(AutomationWorkflow).where(
                AutomationWorkflow.id == workflow_id,
                AutomationWorkflow.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if wf is None:
        raise NotFoundException("Workflow not found")
    if not wf.is_enabled:
        raise NexoraException("Workflow is disabled. Enable it before executing.", status_code=400)

    needs_confirm = wf.requires_confirmation or _has_sensitive_actions(wf.actions)
    execution = WorkflowExecution(
        workflow_id=wf.id,
        organization_id=ctx.organization.id,
        triggered_by_user_id=ctx.user.id,
        confirmed=payload.confirmed,
        status="pending_confirmation" if (needs_confirm and not payload.confirmed) else "running",
        logs=[
            {
                "step": 0,
                "action": "confirmation_gate",
                "status": "awaiting_confirmation"
                if (needs_confirm and not payload.confirmed)
                else "confirmed",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "detail": (
                    "Explicit user confirmation required before executing sensitive external actions."
                    if (needs_confirm and not payload.confirmed)
                    else "Execution authorized."
                ),
            }
        ],
    )
    db.add(execution)
    await db.flush()

    if not (needs_confirm and not payload.confirmed):
        await _run_workflow_execution(db, wf, execution, ctx)

    await record_audit_log(
        db,
        action="automation.workflow_executed",
        resource_type="workflow_execution",
        resource_id=execution.id,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        details={"status": execution.status},
    )
    await db.commit()
    await db.refresh(execution)
    await ws_manager.emit_to_org(
        ctx.organization.id,
        "workflow_execution",
        {"workflow_id": wf.id, "execution_id": execution.id, "status": execution.status},
    )
    return WorkflowExecutionOut(
        id=execution.id,
        workflow_id=execution.workflow_id,
        status=execution.status,
        confirmed=execution.confirmed,
        logs=execution.logs,
        result=execution.result,
        error_message=execution.error_message,
        started_at=execution.started_at,
        completed_at=execution.completed_at,
        created_at=execution.created_at,
    )


@router.post("/executions/{execution_id}/confirm", response_model=WorkflowExecutionOut)
async def confirm_execution(
    execution_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> WorkflowExecutionOut:
    execution = (
        await db.execute(
            select(WorkflowExecution).where(
                WorkflowExecution.id == execution_id,
                WorkflowExecution.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if execution is None:
        raise NotFoundException("Execution not found")
    if execution.status != "pending_confirmation":
        raise NexoraException("Execution is not awaiting confirmation", status_code=400)

    wf = (
        await db.execute(
            select(AutomationWorkflow).where(AutomationWorkflow.id == execution.workflow_id)
        )
    ).scalar_one()

    execution.confirmed = True
    await _run_workflow_execution(db, wf, execution, ctx)
    await db.commit()
    await db.refresh(execution)
    return WorkflowExecutionOut(
        id=execution.id,
        workflow_id=execution.workflow_id,
        status=execution.status,
        confirmed=execution.confirmed,
        logs=execution.logs,
        result=execution.result,
        error_message=execution.error_message,
        started_at=execution.started_at,
        completed_at=execution.completed_at,
        created_at=execution.created_at,
    )


@router.post("/executions/{execution_id}/retry", response_model=WorkflowExecutionOut)
async def retry_execution(
    execution_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> WorkflowExecutionOut:
    execution = (
        await db.execute(
            select(WorkflowExecution).where(
                WorkflowExecution.id == execution_id,
                WorkflowExecution.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if execution is None:
        raise NotFoundException("Execution not found")
    wf = (
        await db.execute(
            select(AutomationWorkflow).where(AutomationWorkflow.id == execution.workflow_id)
        )
    ).scalar_one()
    execution.error_message = None
    execution.confirmed = True
    await _run_workflow_execution(db, wf, execution, ctx)
    await db.commit()
    await db.refresh(execution)
    return WorkflowExecutionOut(
        id=execution.id,
        workflow_id=execution.workflow_id,
        status=execution.status,
        confirmed=execution.confirmed,
        logs=execution.logs,
        result=execution.result,
        error_message=execution.error_message,
        started_at=execution.started_at,
        completed_at=execution.completed_at,
        created_at=execution.created_at,
    )


@router.delete("/{workflow_id}")
async def delete_workflow(
    workflow_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    wf = (
        await db.execute(
            select(AutomationWorkflow).where(
                AutomationWorkflow.id == workflow_id,
                AutomationWorkflow.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if wf is None:
        raise NotFoundException("Workflow not found")
    await db.delete(wf)
    await db.commit()
    return {"message": "Workflow deleted"}
