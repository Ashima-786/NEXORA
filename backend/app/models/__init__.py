"""Export all SQLAlchemy models so Alembic and metadata.create_all discover them."""

from app.models.automation import (
    AutomationWorkflow,
    ConnectedIntegration,
    WorkflowExecution,
)
from app.models.intelligence import (
    AIAgent,
    AgentConfiguration,
    AgentTask,
    Conversation,
    Message,
    TaskExecutionLog,
)
from app.models.lab import (
    CreationArtifact,
    ResearchSession,
    ResearchSource,
    Simulation,
    SimulationScenario,
)
from app.models.memory import DocumentEmbedding, KnowledgeDocument, Memory
from app.models.platform import AuditLog, Notification, Subscription, UsageRecord
from app.models.user import (
    Organization,
    OrganizationMembership,
    RefreshToken,
    User,
    UserProfile,
    UserSecurityToken,
)

__all__ = [
    "AIAgent",
    "AgentConfiguration",
    "AgentTask",
    "AuditLog",
    "AutomationWorkflow",
    "ConnectedIntegration",
    "Conversation",
    "CreationArtifact",
    "DocumentEmbedding",
    "KnowledgeDocument",
    "Memory",
    "Message",
    "Notification",
    "Organization",
    "OrganizationMembership",
    "RefreshToken",
    "ResearchSession",
    "ResearchSource",
    "Simulation",
    "SimulationScenario",
    "Subscription",
    "TaskExecutionLog",
    "UsageRecord",
    "User",
    "UserProfile",
    "UserSecurityToken",
    "WorkflowExecution",
]
