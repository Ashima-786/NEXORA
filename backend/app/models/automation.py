"""Automation workflow, execution, and connected integration/provider models."""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class AutomationWorkflow(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "automation_workflows"
    __table_args__ = (
        Index("ix_workflows_org_enabled", "organization_id", "is_enabled"),
    )

    organization_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    trigger_type: Mapped[str] = mapped_column(
        String(64), default="manual", nullable=False
    )  # manual | schedule | webhook | event
    trigger_config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    actions: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    assigned_agent_slug: Mapped[str] = mapped_column(
        String(64), default="automation", nullable=False
    )
    requires_confirmation: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    executions: Mapped[list["WorkflowExecution"]] = relationship(
        back_populates="workflow", cascade="all, delete-orphan", order_by="WorkflowExecution.created_at.desc()"
    )


class WorkflowExecution(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "workflow_executions"
    __table_args__ = (
        Index("ix_workflow_exec_wf_status", "workflow_id", "status"),
    )

    workflow_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("automation_workflows.id", ondelete="CASCADE"),
        nullable=False,
    )
    organization_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    triggered_by_user_id: Mapped[str | None] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(32), default="pending_confirmation", nullable=False
    )  # pending_confirmation | running | completed | failed | cancelled
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    logs: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    result: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    workflow: Mapped["AutomationWorkflow"] = relationship(back_populates="executions")


class ConnectedIntegration(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Stores AI provider credentials (encrypted) and external connector settings per organization."""

    __tablename__ = "connected_integrations"
    __table_args__ = (
        UniqueConstraint("organization_id", "provider_name", name="uq_org_provider"),
    )

    organization_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    configured_by_user_id: Mapped[str | None] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    category: Mapped[str] = mapped_column(
        String(32), default="ai_provider", nullable=False
    )  # ai_provider | webhook | storage | email
    provider_name: Mapped[str] = mapped_column(String(64), nullable=False)  # gemini | openai | ollama
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    encrypted_api_key: Mapped[str] = mapped_column(Text, default="", nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    default_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    health_status: Mapped[str] = mapped_column(
        String(32), default="unconfigured", nullable=False
    )  # healthy | configured | unconfigured | error
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
