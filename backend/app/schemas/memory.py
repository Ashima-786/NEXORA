"""Memory and knowledge document schemas."""

from datetime import datetime
from pydantic import BaseModel, Field


class MemoryCreate(BaseModel):
    scope: str = Field(default="personal", pattern="^(personal|project|conversation|document)$")
    project_name: str | None = Field(default=None, max_length=120)
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=20000)
    tags: list[str] = Field(default_factory=list)
    permissions: str = Field(default="private", pattern="^(private|organization|restricted)$")
    importance_score: int = Field(default=5, ge=1, le=10)


class MemoryUpdate(BaseModel):
    scope: str | None = Field(default=None, pattern="^(personal|project|conversation|document)$")
    project_name: str | None = Field(default=None, max_length=120)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1, max_length=20000)
    tags: list[str] | None = None
    permissions: str | None = Field(default=None, pattern="^(private|organization|restricted)$")
    importance_score: int | None = Field(default=None, ge=1, le=10)


class MemoryOut(BaseModel):
    id: str
    scope: str
    project_name: str | None = None
    title: str
    content: str
    tags: list[str]
    permissions: str
    source_type: str
    source_id: str | None = None
    related_memory_ids: list[str]
    importance_score: int
    similarity: float | None = None
    created_at: datetime
    updated_at: datetime


class MemorySearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    scope: str | None = None
    limit: int = Field(default=10, ge=1, le=50)


class GraphNode(BaseModel):
    id: str
    label: str
    scope: str
    importance: int


class GraphEdge(BaseModel):
    source: str
    target: str
    weight: float
    relation: str


class MemoryGraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = "text/plain"
    raw_content: str = Field(min_length=1, max_length=500000)
    permissions: str = Field(default="organization", pattern="^(private|organization|restricted)$")


class KnowledgeDocumentOut(BaseModel):
    id: str
    title: str
    filename: str
    content_type: str
    summary: str | None = None
    chunk_count: int
    status: str
    permissions: str
    created_at: datetime


class KnowledgeSearchResult(BaseModel):
    document_id: str
    document_title: str
    chunk_index: int
    chunk_text: str
    similarity: float
