"""Simulation, research, and creation artifact models."""

from sqlalchemy import Float, ForeignKey, Index, Integer, JSON, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Simulation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "simulations"
    __table_args__ = (
        Index("ix_simulations_org_user", "organization_id", "user_id"),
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
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str] = mapped_column(String(64), default="business", nullable=False)
    assumptions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    parameters: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)
    ai_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    uncertainty_note: Mapped[str] = mapped_column(
        String(512),
        default="Model-generated scenario projections reflect mathematical assumptions and AI analysis, not guaranteed future outcomes.",
        nullable=False,
    )

    scenarios: Mapped[list["SimulationScenario"]] = relationship(
        back_populates="simulation", cascade="all, delete-orphan"
    )


class SimulationScenario(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "simulation_scenarios"
    __table_args__ = (
        Index("ix_sim_scenarios_sim", "simulation_id"),
    )

    simulation_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("simulations.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    scenario_type: Mapped[str] = mapped_column(
        String(32), default="baseline", nullable=False
    )  # baseline | optimistic | conservative | stress
    parameters: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    deterministic_metrics: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    time_series: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    confidence_interval: Mapped[str] = mapped_column(String(64), default="±15%", nullable=False)
    ai_narrative: Mapped[str | None] = mapped_column(Text, nullable=True)

    simulation: Mapped["Simulation"] = relationship(back_populates="scenarios")


class ResearchSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "research_sessions"
    __table_args__ = (
        Index("ix_research_org_user", "organization_id", "user_id"),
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
    topic: Mapped[str] = mapped_column(String(300), nullable=False)
    objective: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)
    research_plan: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    evidence_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_interpretation: Mapped[str | None] = mapped_column(Text, nullable=True)
    fact_check_notes: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    report_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)

    sources: Mapped[list["ResearchSource"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class ResearchSource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "research_sources"
    __table_args__ = (
        Index("ix_research_sources_session", "research_session_id"),
    )

    research_session_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("research_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    source_type: Mapped[str] = mapped_column(
        String(64), default="knowledge_base", nullable=False
    )  # knowledge_base | memory | internal_doc | web_reference
    url_or_ref: Mapped[str | None] = mapped_column(String(512), nullable=True)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    reliability_score: Mapped[float] = mapped_column(Float, default=0.8, nullable=False)
    verified: Mapped[bool] = mapped_column(default=False, nullable=False)

    session: Mapped["ResearchSession"] = relationship(back_populates="sources")


class CreationArtifact(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "creation_artifacts"
    __table_args__ = (
        Index("ix_creations_org_user", "organization_id", "user_id"),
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
    creation_type: Mapped[str] = mapped_column(
        String(64), nullable=False
    )  # website | architecture | code | documentation | report | workflow | project_plan
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    files: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    provider: Mapped[str | None] = mapped_column(String(32), nullable=True)
    model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    deployment_status: Mapped[str] = mapped_column(
        String(32), default="not_deployed", nullable=False
    )
    file_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
