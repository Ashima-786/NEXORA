"""API v1 router aggregating all NEXORA module endpoints."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    agents,
    auth,
    automation,
    conversations,
    creation,
    intelligence,
    knowledge,
    memory,
    notifications,
    organizations,
    research,
    security,
    simulations,
    subscriptions,
    tasks,
    usage,
    users,
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(organizations.router)
api_router.include_router(intelligence.router)
api_router.include_router(conversations.router)
api_router.include_router(agents.router)
api_router.include_router(tasks.router)
api_router.include_router(memory.router)
api_router.include_router(knowledge.router)
api_router.include_router(simulations.router)
api_router.include_router(research.router)
api_router.include_router(creation.router)
api_router.include_router(automation.router)
api_router.include_router(security.router)
api_router.include_router(notifications.router)
api_router.include_router(subscriptions.router)
api_router.include_router(usage.router)
