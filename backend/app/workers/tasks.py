"""Background Celery tasks for document re-indexing, token cleanup, and scheduled workflows."""

import asyncio
from datetime import datetime, timezone

from sqlalchemy import delete, select

from app.core.database import AsyncSessionLocal
from app.memory.embeddings import chunk_text, compute_embedding
from app.models.memory import DocumentEmbedding, KnowledgeDocument
from app.models.user import RefreshToken
from app.workers.celery_app import celery_app


async def _reindex_document_async(document_id: str) -> dict:
    async with AsyncSessionLocal() as db:
        doc = (
            await db.execute(
                select(KnowledgeDocument).where(KnowledgeDocument.id == document_id)
            )
        ).scalar_one_or_none()
        if doc is None:
            return {"status": "not_found", "document_id": document_id}

        await db.execute(
            delete(DocumentEmbedding).where(DocumentEmbedding.document_id == doc.id)
        )
        chunks = chunk_text(doc.raw_content)
        for idx, ch in enumerate(chunks):
            db.add(
                DocumentEmbedding(
                    document_id=doc.id,
                    organization_id=doc.organization_id,
                    chunk_index=idx,
                    chunk_text=ch,
                    embedding=compute_embedding(ch),
                    meta_data={"filename": doc.filename, "title": doc.title},
                )
            )
        doc.chunk_count = len(chunks)
        doc.status = "indexed"
        await db.commit()
        return {"status": "reindexed", "document_id": doc.id, "chunks": len(chunks)}


async def _prune_expired_tokens_async() -> int:
    now = datetime.now(timezone.utc)
    async with AsyncSessionLocal() as db:
        res = await db.execute(
            delete(RefreshToken).where(RefreshToken.expires_at < now)
        )
        await db.commit()
        return int(res.rowcount or 0)


@celery_app.task(name="nexora.reindex_document")
def reindex_document(document_id: str) -> dict:
    return asyncio.run(_reindex_document_async(document_id))


@celery_app.task(name="nexora.prune_expired_tokens")
def prune_expired_tokens() -> dict:
    removed = asyncio.run(_prune_expired_tokens_async())
    return {"pruned_refresh_tokens": removed}
