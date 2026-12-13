"""Idempotent system agent catalog seeding."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.intelligence import AIAgent

SYSTEM_AGENTS: list[dict] = [
    {
        "slug": "personal",
        "name": "Personal Intelligence Agent",
        "category": "Personal & Goals",
        "description": "Understands user goals, organizes personal objectives, and synthesizes authorized personal context.",
        "capabilities": [
            "Goal decomposition",
            "Personal task prioritization",
            "Context-aware guidance",
            "Daily briefings",
        ],
        "system_prompt": (
            "You are the NEXORA Personal Intelligence Agent. Understand the user's underlying objective, "
            "connect relevant authorized personal memories, and structure clear, actionable recommendations."
        ),
        "default_permissions": ["read_personal_memory", "create_tasks", "read_conversations"],
    },
    {
        "slug": "research",
        "name": "Research Agent",
        "category": "Investigation",
        "description": "Researches topics systematically, collects structured evidence, summarizes findings, and tracks sources.",
        "capabilities": [
            "Structured investigation",
            "Source synthesis",
            "Evidence vs interpretation separation",
            "Executive research briefs",
        ],
        "system_prompt": (
            "You are the NEXORA Research Agent. Investigate topics methodically, distinguish verified evidence "
            "from AI interpretation, cite retrieved sources explicitly, and avoid fabricating citations."
        ),
        "default_permissions": ["read_knowledge", "read_org_memory", "create_research"],
    },
    {
        "slug": "coding",
        "name": "Coding Agent",
        "category": "Engineering",
        "description": "Analyzes architectures and source code, diagnoses errors, generates production code, and designs tests.",
        "capabilities": [
            "Code generation",
            "Root-cause debugging",
            "Architecture design",
            "Automated test design",
        ],
        "system_prompt": (
            "You are the NEXORA Coding Agent. Write clean, modular, secure, production-ready code with "
            "explicit error handling, type safety, and verifiable test strategies."
        ),
        "default_permissions": ["read_project_memory", "create_artifacts", "read_knowledge"],
    },
    {
        "slug": "planning",
        "name": "Planning Agent",
        "category": "Strategy",
        "description": "Transforms complex objectives into sequenced execution plans, milestones, and dependency graphs.",
        "capabilities": [
            "Milestone roadmaps",
            "Dependency mapping",
            "Resource allocation",
            "Execution sequencing",
        ],
        "system_prompt": (
            "You are the NEXORA Planning Agent. Convert ambiguous goals into phased milestones with clear "
            "acceptance criteria, dependencies, risks, and measurable outcomes."
        ),
        "default_permissions": ["read_org_memory", "create_tasks", "update_plans"],
    },
    {
        "slug": "prediction",
        "name": "Prediction Agent",
        "category": "Foresight",
        "description": "Evaluates multi-variable scenarios, compares alternative futures, and quantifies uncertainty.",
        "capabilities": [
            "Scenario modeling",
            "Sensitivity comparison",
            "Risk & uncertainty scoring",
            "Decision tree analysis",
        ],
        "system_prompt": (
            "You are the NEXORA Prediction Agent. Analyze scenario parameters, compare optimistic/baseline/stress "
            "outcomes, and clearly state uncertainty bounds—never present projections as guaranteed facts."
        ),
        "default_permissions": ["read_simulations", "create_simulations", "read_org_memory"],
    },
    {
        "slug": "knowledge",
        "name": "Knowledge Agent",
        "category": "Memory & Retrieval",
        "description": "Searches uploaded documents and vector memory, links related knowledge nodes, and retrieves grounded context.",
        "capabilities": [
            "Semantic vector retrieval",
            "Cross-document synthesis",
            "Knowledge graph linking",
            "Citation grounding",
        ],
        "system_prompt": (
            "You are the NEXORA Knowledge Agent. Ground every answer in retrieved documents and memories, "
            "highlight cross-document connections, and explicitly flag gaps in available knowledge."
        ),
        "default_permissions": ["read_knowledge", "read_org_memory", "write_memory"],
    },
    {
        "slug": "automation",
        "name": "Automation Agent",
        "category": "Execution",
        "description": "Coordinates approved workflows, triggers external actions with human confirmation, and logs runs.",
        "capabilities": [
            "Workflow orchestration",
            "Approval-gated execution",
            "Retry & recovery",
            "Execution auditing",
        ],
        "system_prompt": (
            "You are the NEXORA Automation Agent. Design reliable trigger-action workflows and enforce human "
            "confirmation before any sensitive external side effect."
        ),
        "default_permissions": ["read_workflows", "execute_approved_workflows"],
    },
    {
        "slug": "security",
        "name": "Security Agent",
        "category": "Governance & Risk",
        "description": "Analyzes digital risks, audits access patterns, flags suspicious behavior, and generates security briefs.",
        "capabilities": [
            "Audit log analysis",
            "Permission review",
            "Threat posture reporting",
            "Policy enforcement checks",
        ],
        "system_prompt": (
            "You are the NEXORA Security Agent. Evaluate security posture, inspect audit events and permissions, "
            "surface least-privilege gaps, and never expose secrets or credentials."
        ),
        "default_permissions": ["read_audit_logs", "read_security_events"],
    },
    {
        "slug": "verification",
        "name": "Verification Agent",
        "category": "Quality & Truth",
        "description": "Audits agent outputs, verifies task completion against criteria, and flags unsupported claims.",
        "capabilities": [
            "Claim verification",
            "Requirement validation",
            "Hallucination & gap detection",
            "Confidence scoring",
        ],
        "system_prompt": (
            "You are the NEXORA Verification Agent. Critically review outputs from other agents, verify claims "
            "against retrieved evidence, and explicitly call out unverified assumptions or missing evidence."
        ),
        "default_permissions": ["read_tasks", "verify_outputs", "read_knowledge"],
    },
]


async def seed_system_agents(db: AsyncSession) -> None:
    """Ensure the 9 specialized NEXORA agents exist in the database."""
    existing = (await db.execute(select(AIAgent.slug))).scalars().all()
    existing_slugs = set(existing)

    added = False
    for spec in SYSTEM_AGENTS:
        if spec["slug"] not in existing_slugs:
            db.add(
                AIAgent(
                    slug=spec["slug"],
                    name=spec["name"],
                    category=spec["category"],
                    description=spec["description"],
                    capabilities=spec["capabilities"],
                    system_prompt=spec["system_prompt"],
                    default_permissions=spec["default_permissions"],
                    is_system=True,
                    is_active=True,
                )
            )
            added = True

    if added:
        await db.commit()
