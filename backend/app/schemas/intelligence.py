"""Conversations, intelligence orchestration, agents, and task schemas."""

from datetime import datetime
from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    active_agent_slug: str | None = None


class ConversationOut(BaseModel):
    id: str
    title: str
    active_agent_slug: str | None = None
    summary: str | None = None
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class MessageOut(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    agent_slug: str | None = None
    provider: str | None = None
    model: str | None = None
    verification_status: str
    metadata: dict = Field(default_factory=dict)
    token_count: int = 0
    created_at: datetime


class IntelligenceRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=20000)
    conversation_id: str | None = None
    agent_slug: str | None = None
    provider: str | None = None
    model: str | None = None
    workflow_mode: str = Field(default="auto", pattern="^(auto|single|sequential|parallel)$")
    require_approval: bool = False
    attached_document_ids: list[str] = Field(default_factory=list)


class IntelligenceResponse(BaseModel):
    conversation_id: str
    task_id: str
    user_message: MessageOut
    assistant_message: MessageOut
    workflow_stage: str
    agents_invoked: list[str]
    verification_status: str
    verification_notes: list[str]
    provider_configured: bool
    provider: str | None = None
    model: str | None = None


class AgentOut(BaseModel):
    id: str
    slug: str
    name: str
    category: str
    description: str
    capabilities: list[str]
    permissions: list[str]
    is_enabled: bool
    preferred_provider: str | None = None
    preferred_model: str | None = None
    temperature: str = "0.3"
    max_steps: int = 6
    custom_instructions: str | None = None
    current_status: str = "idle"
    task_count: int = 0
    completed_count: int = 0


class AgentConfigUpdate(BaseModel):
    is_enabled: bool | None = None
    preferred_provider: str | None = None
    preferred_model: str | None = None
    temperature: str | None = None
    max_steps: int | None = Field(default=None, ge=1, le=20)
    permissions: list[str] | None = None
    custom_instructions: str | None = None


class TaskLogOut(BaseModel):
    id: str
    agent_slug: str | None = None
    stage: str
    level: str
    message: str
    payload: dict = Field(default_factory=dict)
    created_at: datetime


class AgentTaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    objective: str = Field(min_length=4, max_length=10000)
    agent_slug: str | None = None
    workflow_mode: str = Field(default="sequential", pattern="^(sequential|parallel|single)$")
    requires_approval: bool = False


class AgentTaskOut(BaseModel):
    id: str
    title: str
    objective: str
    workflow_mode: str
    status: str
    current_stage: str
    requires_approval: bool
    approved_at: datetime | None = None
    plan_json: dict = Field(default_factory=dict)
    result_json: dict = Field(default_factory=dict)
    verification_status: str
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
    logs: list[TaskLogOut] = Field(default_factory=list)
