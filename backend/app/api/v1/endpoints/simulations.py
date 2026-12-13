"""Future Lab scenario simulation endpoints."""

import json

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.dependencies.auth import AuthContext, get_auth_context
from app.integrations.ai_providers import generate_ai_response
from app.models.lab import Simulation, SimulationScenario
from app.schemas.lab import SimulationCreate, SimulationOut, SimulationScenarioOut
from app.services.audit_service import record_usage
from app.services.ws_manager import ws_manager
from app.simulations.engine import run_deterministic_scenarios

router = APIRouter(prefix="/simulations", tags=["Simulations"])


async def _serialize_sim(db: AsyncSession, sim: Simulation) -> SimulationOut:
    scenarios = (
        await db.execute(
            select(SimulationScenario).where(SimulationScenario.simulation_id == sim.id)
        )
    ).scalars().all()
    return SimulationOut(
        id=sim.id,
        title=sim.title,
        description=sim.description,
        domain=sim.domain,
        assumptions=sim.assumptions,
        parameters=sim.parameters,
        status=sim.status,
        ai_analysis=sim.ai_analysis,
        uncertainty_note=sim.uncertainty_note,
        created_at=sim.created_at,
        scenarios=[
            SimulationScenarioOut(
                id=s.id,
                name=s.name,
                scenario_type=s.scenario_type,
                parameters=s.parameters,
                deterministic_metrics=s.deterministic_metrics,
                time_series=s.time_series,
                risk_score=s.risk_score,
                confidence_interval=s.confidence_interval,
                ai_narrative=s.ai_narrative,
            )
            for s in scenarios
        ],
    )


@router.get("", response_model=list[SimulationOut])
async def list_simulations(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[SimulationOut]:
    sims = (
        await db.execute(
            select(Simulation)
            .where(Simulation.organization_id == ctx.organization.id)
            .order_by(Simulation.created_at.desc())
        )
    ).scalars().all()
    return [await _serialize_sim(db, s) for s in sims]


@router.post("", response_model=SimulationOut, status_code=status.HTTP_201_CREATED)
async def create_simulation(
    payload: SimulationCreate,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> SimulationOut:
    computed = run_deterministic_scenarios(payload.parameters)

    ai_analysis_text: str | None = None
    if payload.include_ai_analysis:
        metrics_summary = json.dumps(
            [
                {
                    "name": c["name"],
                    "metrics": c["deterministic_metrics"],
                    "risk_score": c["risk_score"],
                }
                for c in computed
            ],
            indent=2,
        )
        ai_resp = await generate_ai_response(
            db,
            organization_id=ctx.organization.id,
            system_prompt=(
                "You are the NEXORA Prediction Agent. Analyze deterministic scenario projections. "
                "Always clearly distinguish mathematical calculations from speculative AI interpretation "
                "and highlight key uncertainties and downside risks."
            ),
            user_prompt=(
                f"Simulation Title: {payload.title}\n"
                f"Domain: {payload.domain}\n"
                f"Description: {payload.description}\n"
                f"Assumptions: {payload.assumptions}\n"
                f"Deterministic Results:\n{metrics_summary}"
            ),
        )
        ai_analysis_text = ai_resp.content
        if ai_resp.configured and not ai_resp.error:
            await record_usage(
                db,
                organization_id=ctx.organization.id,
                user_id=ctx.user.id,
                event_type="simulation",
                provider=ai_resp.provider,
                model=ai_resp.model,
                input_tokens=ai_resp.input_tokens,
                output_tokens=ai_resp.output_tokens,
            )

    sim = Simulation(
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        domain=payload.domain,
        assumptions=payload.assumptions,
        parameters=payload.parameters.model_dump(),
        status="completed",
        ai_analysis=ai_analysis_text,
    )
    db.add(sim)
    await db.flush()

    for c in computed:
        db.add(
            SimulationScenario(
                simulation_id=sim.id,
                name=c["name"],
                scenario_type=c["scenario_type"],
                parameters=c["parameters"],
                deterministic_metrics=c["deterministic_metrics"],
                time_series=c["time_series"],
                risk_score=c["risk_score"],
                confidence_interval=c["confidence_interval"],
            )
        )

    await db.commit()
    await db.refresh(sim)
    await ws_manager.emit_to_org(
        ctx.organization.id,
        "simulation_completed",
        {"simulation_id": sim.id, "title": sim.title},
        target_user_id=ctx.user.id,
    )
    return await _serialize_sim(db, sim)


@router.get("/{simulation_id}/export")
async def export_simulation_report(
    simulation_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> Response:
    sim = (
        await db.execute(
            select(Simulation).where(
                Simulation.id == simulation_id,
                Simulation.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if sim is None:
        raise NotFoundException("Simulation not found")
    data = await _serialize_sim(db, sim)

    lines = [
        f"# NEXORA Future Lab Report: {data.title}",
        f"**Domain:** {data.domain}",
        f"**Created:** {data.created_at.isoformat()}",
        "",
        "## Disclaimer",
        f"> {data.uncertainty_note}",
        "",
        "## Description",
        data.description,
        "",
        "## Deterministic Scenario Comparison",
    ]
    for sc in data.scenarios:
        m = sc.deterministic_metrics
        lines.append(
            f"- **{sc.name}** (`{sc.scenario_type}`): Ending Value = {m.get('ending_value')}, "
            f"Net ROI = {m.get('net_roi_percent')}%, Risk Score = {sc.risk_score}, Band = {sc.confidence_interval}"
        )
    if data.ai_analysis:
        lines.extend(["", "## AI-Assisted Interpretation", data.ai_analysis])

    report = "\n".join(lines)
    return Response(
        content=report,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="nexora-simulation-{sim.id[:8]}.md"'
        },
    )


@router.delete("/{simulation_id}")
async def delete_simulation(
    simulation_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    sim = (
        await db.execute(
            select(Simulation).where(
                Simulation.id == simulation_id,
                Simulation.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if sim is None:
        raise NotFoundException("Simulation not found")
    await db.delete(sim)
    await db.commit()
    return {"message": "Simulation deleted"}
