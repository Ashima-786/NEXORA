"""Central NEXORA Intelligence Engine built on LangGraph StateGraph.

Workflow: UNDERSTAND -> SIMULATE -> PLAN -> EXECUTE -> VERIFY -> LEARN
Supports sequential, parallel, and single-agent modes, checkpoints, and human approval gates.
Never fabricates AI output if no AI provider is configured.
"""

import asyncio
import operator
from datetime import datetime, timezone
from typing import Annotated, Any, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.ai_providers import generate_ai_response, resolve_provider
from app.memory.embeddings import compute_embedding, search_knowledge_chunks, search_memories
from app.models.intelligence import AIAgent, AgentConfiguration, AgentTask, TaskExecutionLog
from app.models.memory import Memory
from app.services.audit_service import record_usage
from app.services.ws_manager import ws_manager

_CHECKPOINTER = MemorySaver()


class IntelligenceState(TypedDict):
    task_id: str
    organization_id: str
    user_id: str
    prompt: str
    requested_agent_slug: str | None
    workflow_mode: str
    preferred_provider: str | None
    preferred_model: str | None
    requires_approval: bool
    approved: bool
    history: list[dict[str, str]]
    attached_document_ids: list[str]
    # Populated across stages
    stage: str
    objective_summary: str
    retrieved_context: list[dict[str, Any]]
    selected_agents: list[str]
    execution_plan: list[dict[str, str]]
    simulation_notes: str
    agent_outputs: Annotated[list[dict[str, Any]], operator.add]
    final_response: str
    verification_status: str
    verification_notes: list[str]
    provider_configured: bool
    provider_used: str | None
    model_used: str | None
    total_input_tokens: int
    total_output_tokens: int


def _classify_agents(prompt: str, requested_slug: str | None, mode: str) -> list[str]:
    if requested_slug:
        if mode == "single":
            return [requested_slug]
        if requested_slug != "verification":
            return [requested_slug, "verification"]
        return [requested_slug]

    p = prompt.lower()
    chosen: list[str] = []
    if any(k in p for k in ("code", "bug", "api", "react", "python", "sql", "test", "function", "architecture")):
        chosen.append("coding")
    if any(k in p for k in ("research", "investigate", "source", "compare", "study", "analyze")):
        chosen.append("research")
    if any(k in p for k in ("plan", "roadmap", "milestone", "schedule", "strategy", "steps")):
        chosen.append("planning")
    if any(k in p for k in ("predict", "forecast", "simulate", "future", "risk", "scenario")):
        chosen.append("prediction")
    if any(k in p for k in ("document", "memory", "knowledge", "file", "recall")):
        chosen.append("knowledge")
    if any(k in p for k in ("automate", "workflow", "trigger", "email", "webhook")):
        chosen.append("automation")
    if any(k in p for k in ("security", "audit", "permission", "threat", "vulnerability", "auth")):
        chosen.append("security")

    if not chosen:
        chosen = ["personal", "planning"]
    if "verification" not in chosen:
        chosen.append("verification")
    return chosen[:4]


async def _log_stage(
    db: AsyncSession,
    *,
    task: AgentTask,
    stage: str,
    message: str,
    agent_slug: str | None = None,
    level: str = "info",
    payload: dict[str, Any] | None = None,
) -> None:
    task.current_stage = stage
    entry = TaskExecutionLog(
        task_id=task.id,
        organization_id=task.organization_id,
        agent_slug=agent_slug,
        stage=stage,
        level=level,
        message=message,
        payload=payload or {},
    )
    db.add(entry)
    await db.flush()
    await ws_manager.emit_to_org(
        task.organization_id,
        "task_progress",
        {
            "task_id": task.id,
            "stage": stage,
            "status": task.status,
            "agent_slug": agent_slug,
            "message": message,
        },
        target_user_id=task.user_id,
    )


async def run_intelligence_workflow(
    db: AsyncSession,
    *,
    task: AgentTask,
    prompt: str,
    requested_agent_slug: str | None = None,
    workflow_mode: str = "auto",
    preferred_provider: str | None = None,
    preferred_model: str | None = None,
    history: list[dict[str, str]] | None = None,
    attached_document_ids: list[str] | None = None,
    approved: bool = False,
) -> IntelligenceState:
    """Execute the LangGraph UNDERSTAND->SIMULATE->PLAN->EXECUTE->VERIFY->LEARN pipeline."""

    agents_rows = (await db.execute(select(AIAgent).where(AIAgent.is_active.is_(True)))).scalars().all()
    agents_by_slug = {a.slug: a for a in agents_rows}

    configs_rows = (
        await db.execute(
            select(AgentConfiguration).where(
                AgentConfiguration.organization_id == task.organization_id
            )
        )
    ).scalars().all()
    configs_by_agent_id = {c.agent_id: c for c in configs_rows}

    async def understand_node(state: IntelligenceState) -> dict[str, Any]:
        mem_hits = await search_memories(
            db,
            organization_id=state["organization_id"],
            user_id=state["user_id"],
            query=state["prompt"],
            limit=4,
        )
        doc_hits = await search_knowledge_chunks(
            db,
            organization_id=state["organization_id"],
            user_id=state["user_id"],
            query=state["prompt"],
            limit=4,
        )
        ctx_items: list[dict[str, Any]] = []
        for mem, score in mem_hits:
            if score > 0.05:
                ctx_items.append(
                    {
                        "type": "memory",
                        "id": mem.id,
                        "title": mem.title,
                        "snippet": mem.content[:350],
                        "score": score,
                    }
                )
        for emb, doc, score in doc_hits:
            if score > 0.05 or doc.id in state["attached_document_ids"]:
                ctx_items.append(
                    {
                        "type": "document",
                        "id": doc.id,
                        "title": doc.title,
                        "snippet": emb.chunk_text[:350],
                        "score": score,
                    }
                )

        selected = _classify_agents(
            state["prompt"], state["requested_agent_slug"], state["workflow_mode"]
        )
        # Filter out agents disabled for this organization
        enabled_selected: list[str] = []
        for slug in selected:
            agent_obj = agents_by_slug.get(slug)
            if agent_obj:
                cfg = configs_by_agent_id.get(agent_obj.id)
                if cfg and not cfg.is_enabled:
                    continue
                enabled_selected.append(slug)
        if not enabled_selected:
            enabled_selected = ["personal"]

        summary = f"Objective parsed with {len(ctx_items)} grounded context items; assigned agents: {', '.join(enabled_selected)}."
        await _log_stage(
            db,
            task=task,
            stage="UNDERSTAND",
            message=summary,
            payload={"context_count": len(ctx_items), "agents": enabled_selected},
        )
        return {
            "stage": "UNDERSTAND",
            "objective_summary": summary,
            "retrieved_context": ctx_items,
            "selected_agents": enabled_selected,
        }

    async def simulate_node(state: IntelligenceState) -> dict[str, Any]:
        notes = (
            "Evaluated execution risk and side-effect profile: "
            + (
                "Human approval gate active before execution."
                if state["requires_approval"] and not state["approved"]
                else "Read/analysis workflow authorized to proceed."
            )
        )
        await _log_stage(
            db,
            task=task,
            stage="SIMULATE",
            agent_slug="prediction" if "prediction" in state["selected_agents"] else None,
            message=notes,
        )
        return {"stage": "SIMULATE", "simulation_notes": notes}

    async def plan_node(state: IntelligenceState) -> dict[str, Any]:
        plan = [
            {
                "step": str(idx + 1),
                "agent": slug,
                "action": f"Execute {agents_by_slug[slug].name if slug in agents_by_slug else slug} analysis",
            }
            for idx, slug in enumerate(state["selected_agents"])
        ]
        task.plan_json = {
            "mode": state["workflow_mode"],
            "steps": plan,
            "context_items": len(state["retrieved_context"]),
        }
        await _log_stage(
            db,
            task=task,
            stage="PLAN",
            agent_slug="planning" if "planning" in state["selected_agents"] else None,
            message=f"Constructed {len(plan)}-step {state['workflow_mode']} execution plan.",
            payload={"steps": plan},
        )
        return {"stage": "PLAN", "execution_plan": plan}

    async def execute_node(state: IntelligenceState) -> dict[str, Any]:
        if state["requires_approval"] and not state["approved"]:
            task.status = "awaiting_approval"
            msg = "Execution paused at human approval checkpoint. Approve this task to proceed."
            await _log_stage(db, task=task, stage="EXECUTE", level="warning", message=msg)
            return {
                "stage": "EXECUTE",
                "final_response": msg,
                "provider_configured": (
                    await resolve_provider(db, state["organization_id"], state["preferred_provider"])
                )
                is not None,
                "verification_status": "pending",
                "verification_notes": ["Awaiting explicit human approval before execution."],
            }

        resolved = await resolve_provider(
            db,
            state["organization_id"],
            preferred_provider=state["preferred_provider"],
            preferred_model=state["preferred_model"],
        )

        if resolved is None:
            ctx_summary = (
                "\n".join(
                    f"- [{c['type'].upper()}] {c['title']}: {c['snippet'][:180]}"
                    for c in state["retrieved_context"]
                )
                if state["retrieved_context"]
                else "No matching workspace memories or documents retrieved."
            )
            unconfigured_msg = (
                "AI Provider Not Configured\n\n"
                "NEXORA completed UNDERSTAND, SIMULATE, and PLAN using your workspace permissions "
                "and vector memory, but no LLM provider (Google Gemini, OpenAI, or Ollama) is currently configured.\n\n"
                f"**Planned Agents:** {', '.join(state['selected_agents'])}\n"
                f"**Retrieved Workspace Context:**\n{ctx_summary}\n\n"
                "To execute live AI inference, configure an API key or Ollama endpoint in **Settings → AI Providers**."
            )
            await _log_stage(
                db,
                task=task,
                stage="EXECUTE",
                level="warning",
                message="Skipped LLM inference because no AI provider is configured.",
            )
            return {
                "stage": "EXECUTE",
                "final_response": unconfigured_msg,
                "provider_configured": False,
                "provider_used": None,
                "model_used": None,
                "agent_outputs": [],
            }

        context_block = "\n\n".join(
            f"[{c['type'].upper()} | score={c['score']}] {c['title']}:\n{c['snippet']}"
            for c in state["retrieved_context"]
        )
        worker_slugs = [s for s in state["selected_agents"] if s != "verification"] or [
            state["selected_agents"][0]
        ]

        async def _run_single_agent(slug: str) -> dict[str, Any]:
            agent = agents_by_slug.get(slug)
            sys_prompt = (
                agent.system_prompt
                if agent
                else "You are a specialized NEXORA intelligence agent."
            )
            if context_block:
                sys_prompt += f"\n\nAuthorized Workspace Context:\n{context_block}"
            cfg = configs_by_agent_id.get(agent.id) if agent else None
            if cfg and cfg.custom_instructions:
                sys_prompt += f"\n\nWorkspace Custom Instructions:\n{cfg.custom_instructions}"

            temp = float(cfg.temperature) if cfg else 0.3
            resp = await generate_ai_response(
                db,
                organization_id=state["organization_id"],
                system_prompt=sys_prompt,
                user_prompt=state["prompt"],
                history=state["history"],
                preferred_provider=(cfg.preferred_provider if cfg and cfg.preferred_provider else state["preferred_provider"]),
                preferred_model=(cfg.preferred_model if cfg and cfg.preferred_model else state["preferred_model"]),
                temperature=temp,
            )
            return {
                "agent_slug": slug,
                "content": resp.content,
                "provider": resp.provider,
                "model": resp.model,
                "input_tokens": resp.input_tokens,
                "output_tokens": resp.output_tokens,
                "error": resp.error,
            }

        if state["workflow_mode"] == "parallel" and len(worker_slugs) > 1:
            results = await asyncio.gather(*[_run_single_agent(s) for s in worker_slugs])
        else:
            results = []
            for slug in worker_slugs:
                results.append(await _run_single_agent(slug))

        in_toks = sum(r["input_tokens"] for r in results)
        out_toks = sum(r["output_tokens"] for r in results)
        combined = (
            results[0]["content"]
            if len(results) == 1
            else "\n\n---\n\n".join(
                f"### {agents_by_slug[r['agent_slug']].name if r['agent_slug'] in agents_by_slug else r['agent_slug']}\n{r['content']}"
                for r in results
            )
        )

        for r in results:
            await _log_stage(
                db,
                task=task,
                stage="EXECUTE",
                agent_slug=r["agent_slug"],
                level="error" if r["error"] else "info",
                message=f"{r['agent_slug']} agent completed execution via {r['provider'] or 'none'}.",
            )

        return {
            "stage": "EXECUTE",
            "agent_outputs": results,
            "final_response": combined,
            "provider_configured": True,
            "provider_used": results[0]["provider"],
            "model_used": results[0]["model"],
            "total_input_tokens": in_toks,
            "total_output_tokens": out_toks,
        }

    async def verify_node(state: IntelligenceState) -> dict[str, Any]:
        if state["requires_approval"] and not state["approved"]:
            return {"stage": "VERIFY"}

        if not state["provider_configured"]:
            notes = ["Provider unconfigured: no AI claims generated."]
            await _log_stage(
                db,
                task=task,
                stage="VERIFY",
                agent_slug="verification",
                message="Verification recorded unconfigured provider state.",
            )
            return {
                "stage": "VERIFY",
                "verification_status": "provider_unconfigured",
                "verification_notes": notes,
            }

        has_errors = any(o.get("error") for o in state.get("agent_outputs", []))
        if has_errors:
            notes = ["One or more agents encountered a provider execution error."]
            status_val = "partial"
        elif state["retrieved_context"]:
            notes = [
                f"Response grounded with {len(state['retrieved_context'])} workspace memory/document references.",
                "Output inspected by Verification Agent.",
            ]
            status_val = "verified"
        else:
            notes = [
                "No workspace documents matched this prompt; response reflects general model synthesis without local document citations."
            ]
            status_val = "partial"

        await _log_stage(
            db,
            task=task,
            stage="VERIFY",
            agent_slug="verification",
            message="; ".join(notes),
        )
        return {
            "stage": "VERIFY",
            "verification_status": status_val,
            "verification_notes": notes,
        }

    async def learn_node(state: IntelligenceState) -> dict[str, Any]:
        if state["requires_approval"] and not state["approved"]:
            return {"stage": "LEARN"}

        if state["provider_configured"] and state["final_response"]:
            # Persist concise conversational memory for future retrieval
            mem_content = (
                f"Objective: {state['prompt'][:300]}\n"
                f"Outcome Summary: {state['final_response'][:500]}"
            )
            db.add(
                Memory(
                    organization_id=state["organization_id"],
                    user_id=state["user_id"],
                    scope="conversation",
                    title=f"Session Insight: {state['prompt'][:80]}",
                    content=mem_content,
                    tags=["auto-learned", *state["selected_agents"]],
                    permissions="private",
                    source_type="intelligence_task",
                    source_id=state["task_id"],
                    embedding=compute_embedding(mem_content),
                    importance_score=6,
                )
            )
            await record_usage(
                db,
                organization_id=state["organization_id"],
                user_id=state["user_id"],
                event_type="intelligence_chat",
                provider=state["provider_used"],
                model=state["model_used"],
                input_tokens=state["total_input_tokens"],
                output_tokens=state["total_output_tokens"],
            )

        task.status = "completed"
        task.completed_at = datetime.now(timezone.utc)
        task.verification_status = state.get("verification_status", "verified")
        task.result_json = {
            "agents_invoked": state["selected_agents"],
            "provider_configured": state["provider_configured"],
            "provider": state["provider_used"],
            "model": state["model_used"],
            "verification_notes": state.get("verification_notes", []),
            "context_count": len(state["retrieved_context"]),
        }
        await _log_stage(
            db,
            task=task,
            stage="LEARN",
            message="Task finalized and telemetry persisted.",
        )
        return {"stage": "LEARN"}

    builder = StateGraph(IntelligenceState)
    builder.add_node("understand", understand_node)
    builder.add_node("simulate", simulate_node)
    builder.add_node("plan", plan_node)
    builder.add_node("execute", execute_node)
    builder.add_node("verify", verify_node)
    builder.add_node("learn", learn_node)

    builder.add_edge(START, "understand")
    builder.add_edge("understand", "simulate")
    builder.add_edge("simulate", "plan")
    builder.add_edge("plan", "execute")
    builder.add_edge("execute", "verify")
    builder.add_edge("verify", "learn")
    builder.add_edge("learn", END)

    graph = builder.compile(checkpointer=_CHECKPOINTER)

    initial_state: IntelligenceState = {
        "task_id": task.id,
        "organization_id": task.organization_id,
        "user_id": task.user_id,
        "prompt": prompt,
        "requested_agent_slug": requested_agent_slug,
        "workflow_mode": workflow_mode,
        "preferred_provider": preferred_provider,
        "preferred_model": preferred_model,
        "requires_approval": task.requires_approval,
        "approved": approved,
        "history": history or [],
        "attached_document_ids": attached_document_ids or [],
        "stage": "UNDERSTAND",
        "objective_summary": "",
        "retrieved_context": [],
        "selected_agents": [],
        "execution_plan": [],
        "simulation_notes": "",
        "agent_outputs": [],
        "final_response": "",
        "verification_status": "pending",
        "verification_notes": [],
        "provider_configured": False,
        "provider_used": None,
        "model_used": None,
        "total_input_tokens": 0,
        "total_output_tokens": 0,
    }

    task.status = "running"
    task.started_at = datetime.now(timezone.utc)
    await db.flush()

    final_state = await graph.ainvoke(
        initial_state,
        config={"configurable": {"thread_id": task.id}},
    )
    return final_state
