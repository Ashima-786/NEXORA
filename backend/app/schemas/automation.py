"""Automation workflows and AI provider integration schemas."""

from datetime import datetime
from pydantic import BaseModel, Field


class WorkflowActionSchema(BaseModel):
    type: str = Field(min_length=2, max_length=64)
    label: str = Field(min_length=2, max_length=160)
    target: str | None = None
    is_sensitive: bool = False
    parameters: dict = Field(default_factory=dict)


class WorkflowCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    trigger_type: str = Field(default="manual", pattern="^(manual|schedule|webhook|event)$")
    trigger_config: dict = Field(default_factory=dict)
    actions: list[WorkflowActionSchema] = Field(min_length=1)
    assigned_agent_slug: str = Field(default="automation", max_length=64)
    requires_confirmation: bool = True
    is_enabled: bool = True


class WorkflowUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    trigger_type: str | None = Field(default=None, pattern="^(manual|schedule|webhook|event)$")
    trigger_config: dict | None = None
    actions: list[WorkflowActionSchema] | None = None
    assigned_agent_slug: str | None = None
    requires_confirmation: bool | None = None
    is_enabled: bool | None = None


class WorkflowExecutionOut(BaseModel):
    id: str
    workflow_id: str
    status: str
    confirmed: bool
    logs: list[dict]
    result: dict
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class WorkflowOut(BaseModel):
    id: str
    name: str
    description: str | None = None
    trigger_type: str
    trigger_config: dict
    actions: list[dict]
    assigned_agent_slug: str
    requires_confirmation: bool
    is_enabled: bool
    last_run_at: datetime | None = None
    created_at: datetime
    executions: list[WorkflowExecutionOut] = Field(default_factory=list)


class WorkflowExecuteRequest(BaseModel):
    confirmed: bool = False
    input_payload: dict = Field(default_factory=dict)


class ProviderConfigUpsert(BaseModel):
    provider_name: str = Field(pattern="^(gemini|openai|ollama)$")
    api_key: str | None = None
    base_url: str | None = None
    default_model: str | None = None
    is_enabled: bool = True
    is_default: bool = False


class ProviderConfigOut(BaseModel):
    id: str | None = None
    provider_name: str
    display_name: str
    is_enabled: bool
    is_default: bool
    is_configured: bool
    masked_key: str = ""
    base_url: str | None = None
    default_model: str | None = None
    health_status: str
    last_checked_at: datetime | None = None
    source: str = "database"  # database | environment | unconfigured


class ProviderHealthOut(BaseModel):
    provider_name: str
    status: str
    configured: bool
    model: str | None = None
    detail: str
    checked_at: datetime
