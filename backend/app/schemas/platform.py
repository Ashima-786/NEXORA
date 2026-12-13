"""Notifications, audit logs, subscriptions, usage, and dashboard overview schemas."""

from datetime import datetime
from pydantic import BaseModel, Field


class NotificationOut(BaseModel):
    id: str
    category: str
    severity: str
    title: str
    message: str
    link: str | None = None
    is_read: bool
    created_at: datetime


class AuditLogOut(BaseModel):
    id: str
    user_id: str | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    ip_address: str | None = None
    status: str
    details: dict
    created_at: datetime


class SubscriptionOut(BaseModel):
    id: str
    plan_tier: str
    status: str
    monthly_token_limit: int
    monthly_agent_runs_limit: int
    max_team_members: int
    current_period_start: datetime
    current_period_end: datetime


class SubscriptionUpdate(BaseModel):
    plan_tier: str = Field(pattern="^(core|pro|enterprise)$")


class UsageSummaryOut(BaseModel):
    total_tokens: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    agent_runs_count: int
    monthly_token_limit: int
    monthly_agent_runs_limit: int
    by_event_type: dict[str, int]
    by_provider: dict[str, int]
    daily_series: list[dict]


class DashboardOverviewOut(BaseModel):
    greeting: str
    user_name: str
    organization_name: str
    active_tasks_count: int
    completed_tasks_count: int
    conversations_count: int
    memories_count: int
    documents_count: int
    simulations_count: int
    workflows_count: int
    unread_notifications_count: int
    configured_providers_count: int
    recent_tasks: list[dict]
    recent_conversations: list[dict]
    agent_activity: list[dict]
    usage_summary: UsageSummaryOut
    notifications: list[NotificationOut]
