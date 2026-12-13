"""Research Universe endpoints: multi-agent investigation, sources, fact-checking."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.dependencies.auth import AuthContext, get_auth_context
from app.integrations.ai_providers import generate_ai_response
from app.memory.embeddings import search_knowledge_chunks, search_memories
from app.models.lab import ResearchSession, ResearchSource
from app.schemas.lab import ResearchCreate, ResearchOut, ResearchSourceOut
from app.services.audit_service import record_usage

router = APIRouter(prefix="/research", tags=["Research"])


async def _serialize_research(db: AsyncSession, r: ResearchSession) -> ResearchOut:
    sources = (
        await db.execute(
            select(ResearchSource).where(ResearchSource.research_session_id == r.id)
        )
    ).scalars().all()
    return ResearchOut(
        id=r.id,
        topic=r.topic,
        objective=r.objective,
        status=r.status,
        research_plan=r.research_plan,
        evidence_summary=r.evidence_summary,
        ai_interpretation=r.ai_interpretation,
        fact_check_notes=r.fact_check_notes,
        confidence_score=r.confidence_score,
        report_markdown=r.report_markdown,
        created_at=r.created_at,
        sources=[
            ResearchSourceOut(
                id=s.id,
                title=s.title,
                source_type=s.source_type,
                url_or_ref=s.url_or_ref,
                excerpt=s.excerpt,
                reliability_score=s.reliability_score,
                verified=s.verified,
            )
            for s in sources
        ],
    )


@router.get("", response_model=list[ResearchOut])
async def list_research(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[ResearchOut]:
    rows = (
        await db.execute(
            select(ResearchSession)
            .where(ResearchSession.organization_id == ctx.organization.id)
            .order_by(ResearchSession.created_at.desc())
        )
    ).scalars().all()
    return [await _serialize_research(db, r) for r in rows]


@router.post("", response_model=ResearchOut, status_code=status.HTTP_201_CREATED)
async def create_research(
    payload: ResearchCreate,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ResearchOut:
    plan = [
        f"Define investigation scope for: {payload.topic}",
        "Query indexed workspace knowledge documents for primary evidence",
        "Cross-reference organizational & personal memories",
        "Synthesize AI interpretation separately from retrieved evidence",
        "Run Verification Agent fact-check and confidence assessment",
    ]

    collected_sources: list[dict] = []
    if payload.include_knowledge_base:
        doc_hits = await search_knowledge_chunks(
            db,
            organization_id=ctx.organization.id,
            user_id=ctx.user.id,
            query=payload.topic,
            limit=5,
        )
        for emb, doc, score in doc_hits:
            if score > 0.05:
                collected_sources.append(
                    {
                        "title": f"{doc.title} (chunk {emb.chunk_index + 1})",
                        "source_type": "knowledge_base",
                        "url_or_ref": f"doc:{doc.id}",
                        "excerpt": emb.chunk_text[:500],
                        "reliability_score": round(min(0.98, max(0.4, score + 0.35)), 2),
                        "verified": True,
                    }
                )

    if payload.include_memories:
        mem_hits = await search_memories(
            db,
            organization_id=ctx.organization.id,
            user_id=ctx.user.id,
            query=payload.topic,
            limit=4,
        )
        for mem, score in mem_hits:
            if score > 0.08:
                collected_sources.append(
                    {
                        "title": mem.title,
                        "source_type": "memory",
                        "url_or_ref": f"memory:{mem.id}",
                        "excerpt": mem.content[:400],
                        "reliability_score": round(min(0.92, max(0.35, score + 0.25)), 2),
                        "verified": mem.source_type != "ai_speculation",
                    }
                )

    evidence_summary = (
        "\n".join(
            f"- [{s['source_type']}] **{s['title']}** (reliability {s['reliability_score']}): {s['excerpt'][:220]}"
            for s in collected_sources
        )
        if collected_sources
        else "No matching documents or memories were found in the current workspace knowledge base."
    )

    ai_resp = await generate_ai_response(
        db,
        organization_id=ctx.organization.id,
        system_prompt=(
            "You are the NEXORA Research Agent. Analyze the topic using ONLY the provided workspace "
            "evidence where available, clearly state what is supported by retrieved evidence versus "
            "broader domain reasoning, and flag gaps."
        ),
        user_prompt=(
            f"Topic: {payload.topic}\n"
            f"Objective: {payload.objective or 'Comprehensive investigation'}\n\n"
            f"Retrieved Workspace Evidence:\n{evidence_summary}"
        ),
    )

    if ai_resp.configured and not ai_resp.error:
        await record_usage(
            db,
            organization_id=ctx.organization.id,
            user_id=ctx.user.id,
            event_type="research",
            provider=ai_resp.provider,
            model=ai_resp.model,
            input_tokens=ai_resp.input_tokens,
            output_tokens=ai_resp.output_tokens,
        )

    fact_checks = [
        {
            "check": "Workspace evidence grounding",
            "status": "passed" if collected_sources else "gap_detected",
            "detail": (
                f"{len(collected_sources)} workspace source excerpts retrieved."
                if collected_sources
                else "0 matching local documents found; upload documents to Knowledge Base for citation-backed verification."
            ),
        },
        {
            "check": "AI synthesis availability",
            "status": "passed" if (ai_resp.configured and not ai_resp.error) else "unconfigured",
            "detail": (
                f"Synthesized via {ai_resp.provider} ({ai_resp.model})."
                if ai_resp.configured and not ai_resp.error
                else "No configured AI provider executed live synthesis."
            ),
        },
    ]

    confidence = round(
        min(
            0.95,
            (0.45 if collected_sources else 0.1)
            + (0.35 if ai_resp.configured and not ai_resp.error else 0.0)
            + min(0.15, len(collected_sources) * 0.03),
        ),
        2,
    )

    report_md = (
        f"# Research Report: {payload.topic}\n\n"
        f"**Confidence Score:** {int(confidence * 100)}%\n\n"
        f"## 1. Retrieved Evidence (Grounded)\n{evidence_summary}\n\n"
        f"## 2. AI Interpretation\n{ai_resp.content}\n"
    )

    session = ResearchSession(
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        topic=payload.topic.strip(),
        objective=payload.objective,
        status="completed",
        research_plan=plan,
        evidence_summary=evidence_summary,
        ai_interpretation=ai_resp.content,
        fact_check_notes=fact_checks,
        confidence_score=confidence,
        report_markdown=report_md,
    )
    db.add(session)
    await db.flush()

    for s in collected_sources:
        db.add(
            ResearchSource(
                research_session_id=session.id,
                title=s["title"],
                source_type=s["source_type"],
                url_or_ref=s["url_or_ref"],
                excerpt=s["excerpt"],
                reliability_score=s["reliability_score"],
                verified=s["verified"],
            )
        )

    await db.commit()
    await db.refresh(session)
    return await _serialize_research(db, session)


@router.delete("/{research_id}")
async def delete_research(
    research_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    row = (
        await db.execute(
            select(ResearchSession).where(
                ResearchSession.id == research_id,
                ResearchSession.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise NotFoundException("Research session not found")
    await db.delete(row)
    await db.commit()
    return {"message": "Research session deleted"}
