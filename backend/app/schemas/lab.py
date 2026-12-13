"""Simulation, research, and creation studio Pydantic schemas."""

from datetime import datetime
from pydantic import BaseModel, Field


class SimulationParameters(BaseModel):
    initial_value: float = Field(default=100000.0, gt=0)
    monthly_growth_rate: float = Field(default=0.06, ge=-0.9, le=2.0)
    monthly_cost: float = Field(default=15000.0, ge=0)
    volatility: float = Field(default=0.12, ge=0.0, le=1.0)
    horizon_months: int = Field(default=12, ge=3, le=60)
    adoption_rate: float = Field(default=0.25, ge=0.0, le=1.0)


class SimulationCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: str = Field(min_length=4, max_length=5000)
    domain: str = Field(default="business", max_length=64)
    assumptions: list[str] = Field(default_factory=list)
    parameters: SimulationParameters = Field(default_factory=SimulationParameters)
    include_ai_analysis: bool = True


class SimulationScenarioOut(BaseModel):
    id: str
    name: str
    scenario_type: str
    parameters: dict
    deterministic_metrics: dict
    time_series: list[dict]
    risk_score: float
    confidence_interval: str
    ai_narrative: str | None = None


class SimulationOut(BaseModel):
    id: str
    title: str
    description: str
    domain: str
    assumptions: list[str]
    parameters: dict
    status: str
    ai_analysis: str | None = None
    uncertainty_note: str
    scenarios: list[SimulationScenarioOut] = Field(default_factory=list)
    created_at: datetime


class ResearchCreate(BaseModel):
    topic: str = Field(min_length=3, max_length=300)
    objective: str | None = Field(default=None, max_length=5000)
    include_knowledge_base: bool = True
    include_memories: bool = True


class ResearchSourceOut(BaseModel):
    id: str
    title: str
    source_type: str
    url_or_ref: str | None = None
    excerpt: str
    reliability_score: float
    verified: bool


class ResearchOut(BaseModel):
    id: str
    topic: str
    objective: str | None = None
    status: str
    research_plan: list[str]
    evidence_summary: str | None = None
    ai_interpretation: str | None = None
    fact_check_notes: list[dict]
    confidence_score: float
    report_markdown: str | None = None
    sources: list[ResearchSourceOut] = Field(default_factory=list)
    created_at: datetime


class CreationRequest(BaseModel):
    creation_type: str = Field(
        pattern="^(website|architecture|code|documentation|report|workflow|project_plan)$"
    )
    title: str = Field(min_length=2, max_length=255)
    prompt: str = Field(min_length=4, max_length=10000)
    tech_stack: str | None = Field(default=None, max_length=200)


class CreationFileOut(BaseModel):
    path: str
    language: str
    content: str


class CreationOut(BaseModel):
    id: str
    creation_type: str
    title: str
    prompt: str
    files: list[CreationFileOut]
    summary: str | None = None
    provider: str | None = None
    model: str | None = None
    deployment_status: str
    file_count: int
    created_at: datetime
