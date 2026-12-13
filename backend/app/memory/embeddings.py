"""Vector embedding generation, chunking, and semantic retrieval engine."""

import hashlib
import math
import re
from typing import Iterable

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.memory import DocumentEmbedding, KnowledgeDocument, Memory

EMBEDDING_DIM = 384


def compute_embedding(text: str, dim: int = EMBEDDING_DIM) -> list[float]:
    """Compute a deterministic normalized 384-d semantic hashing vector.

    Uses character n-grams and word unigrams/bigrams so semantic similarity works
    offline and consistently across both pgvector (PostgreSQL) and SQLite.
    """
    vec = [0.0] * dim
    normalized = re.sub(r"\s+", " ", text.lower()).strip()
    if not normalized:
        return vec

    tokens = re.findall(r"[a-z0-9_]+", normalized)
    features: list[tuple[str, float]] = []
    for tok in tokens:
        features.append((f"w:{tok}", 1.5))
        if len(tok) >= 4:
            for i in range(len(tok) - 2):
                features.append((f"c:{tok[i:i+3]}", 0.5))
    for i in range(len(tokens) - 1):
        features.append((f"b:{tokens[i]}_{tokens[i+1]}", 1.2))

    for feat, weight in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        h = int.from_bytes(digest, "little")
        idx = h % dim
        sign = 1.0 if ((h >> 12) & 1) == 0 else -1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [round(v / norm, 6) for v in vec]
    return vec


def cosine_similarity(a: Iterable[float] | None, b: Iterable[float] | None) -> float:
    if not a or not b:
        return 0.0
    a_list = list(a)
    b_list = list(b)
    if len(a_list) != len(b_list):
        return 0.0
    dot = sum(x * y for x, y in zip(a_list, b_list))
    na = math.sqrt(sum(x * x for x in a_list))
    nb = math.sqrt(sum(y * y for y in b_list))
    if na == 0 or nb == 0:
        return 0.0
    return round(max(-1.0, min(1.0, dot / (na * nb))), 4)


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    """Split document text into overlapping chunks for indexing."""
    cleaned = text.strip()
    if not cleaned:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        chunks.append(cleaned[start:end])
        if end == len(cleaned):
            break
        start = max(0, end - overlap)
    return chunks


async def search_memories(
    db: AsyncSession,
    *,
    organization_id: str,
    user_id: str,
    query: str,
    scope: str | None = None,
    limit: int = 10,
) -> list[tuple[Memory, float]]:
    """Tenant-isolated and permission-checked semantic memory search.

    Uses native pgvector cosine_distance on PostgreSQL and Python cosine scoring on SQLite.
    """
    q_vec = compute_embedding(query)

    if settings.is_postgres and settings.USE_PGVECTOR:
        distance_expr = Memory.embedding.cosine_distance(q_vec)
        stmt = (
            select(Memory, (1.0 - distance_expr).label("similarity"))
            .where(
                Memory.organization_id == organization_id,
                Memory.embedding.is_not(None),
                or_(Memory.permissions != "private", Memory.user_id == user_id),
            )
            .order_by(distance_expr.asc())
            .limit(limit)
        )
        if scope:
            stmt = stmt.where(Memory.scope == scope)
        rows = (await db.execute(stmt)).all()
        return [(mem, round(float(sim or 0.0), 4)) for mem, sim in rows]

    stmt = select(Memory).where(Memory.organization_id == organization_id)
    if scope:
        stmt = stmt.where(Memory.scope == scope)
    rows = (await db.execute(stmt)).scalars().all()

    q_terms = set(re.findall(r"[a-z0-9_]+", query.lower()))
    scored: list[tuple[Memory, float]] = []
    for mem in rows:
        if mem.permissions == "private" and mem.user_id != user_id:
            continue
        vec_score = cosine_similarity(q_vec, mem.embedding) if mem.embedding else 0.0
        mem_terms = set(re.findall(r"[a-z0-9_]+", f"{mem.title} {mem.content}".lower()))
        lexical = len(q_terms & mem_terms) / max(1, len(q_terms)) if q_terms else 0.0
        score = round(0.7 * vec_score + 0.3 * lexical, 4)
        scored.append((mem, score))

    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:limit]


async def search_knowledge_chunks(
    db: AsyncSession,
    *,
    organization_id: str,
    user_id: str,
    query: str,
    limit: int = 6,
) -> list[tuple[DocumentEmbedding, KnowledgeDocument, float]]:
    """Tenant-isolated semantic search over indexed document chunks."""
    q_vec = compute_embedding(query)

    if settings.is_postgres and settings.USE_PGVECTOR:
        distance_expr = DocumentEmbedding.embedding.cosine_distance(q_vec)
        stmt = (
            select(
                DocumentEmbedding,
                KnowledgeDocument,
                (1.0 - distance_expr).label("similarity"),
            )
            .join(KnowledgeDocument, KnowledgeDocument.id == DocumentEmbedding.document_id)
            .where(
                DocumentEmbedding.organization_id == organization_id,
                or_(
                    KnowledgeDocument.permissions != "private",
                    KnowledgeDocument.user_id == user_id,
                ),
            )
            .order_by(distance_expr.asc())
            .limit(limit)
        )
        rows = (await db.execute(stmt)).all()
        return [(emb, doc, round(float(sim or 0.0), 4)) for emb, doc, sim in rows]

    stmt = (
        select(DocumentEmbedding, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeDocument.id == DocumentEmbedding.document_id)
        .where(DocumentEmbedding.organization_id == organization_id)
    )
    rows = (await db.execute(stmt)).all()

    scored: list[tuple[DocumentEmbedding, KnowledgeDocument, float]] = []
    for emb, doc in rows:
        if doc.permissions == "private" and doc.user_id != user_id:
            continue
        score = cosine_similarity(q_vec, emb.embedding)
        scored.append((emb, doc, score))

    scored.sort(key=lambda item: item[2], reverse=True)
    return scored[:limit]
