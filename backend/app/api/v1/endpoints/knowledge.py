"""Knowledge document ingestion, chunking, vector indexing, and semantic retrieval."""

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ForbiddenException, NexoraException, NotFoundException
from app.dependencies.auth import AuthContext, get_auth_context
from app.memory.embeddings import chunk_text, compute_embedding, search_knowledge_chunks
from app.models.memory import DocumentEmbedding, KnowledgeDocument
from app.schemas.memory import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentOut,
    KnowledgeSearchResult,
)

router = APIRouter(prefix="/knowledge", tags=["Knowledge"])


async def _ingest_document(
    db: AsyncSession,
    *,
    ctx: AuthContext,
    title: str,
    filename: str,
    content_type: str,
    raw_content: str,
    permissions: str,
) -> KnowledgeDocumentOut:
    chunks = chunk_text(raw_content)
    if not chunks:
        raise NexoraException("Document contains no indexable text", status_code=400)

    summary = raw_content.strip()[:280] + ("..." if len(raw_content.strip()) > 280 else "")
    doc = KnowledgeDocument(
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        title=title.strip(),
        filename=filename.strip(),
        content_type=content_type,
        raw_content=raw_content,
        summary=summary,
        chunk_count=len(chunks),
        status="indexed",
        permissions=permissions,
    )
    db.add(doc)
    await db.flush()

    for idx, ch in enumerate(chunks):
        db.add(
            DocumentEmbedding(
                document_id=doc.id,
                organization_id=ctx.organization.id,
                chunk_index=idx,
                chunk_text=ch,
                embedding=compute_embedding(ch),
                meta_data={"filename": filename, "title": title},
            )
        )

    await db.commit()
    await db.refresh(doc)
    return KnowledgeDocumentOut(
        id=doc.id,
        title=doc.title,
        filename=doc.filename,
        content_type=doc.content_type,
        summary=doc.summary,
        chunk_count=doc.chunk_count,
        status=doc.status,
        permissions=doc.permissions,
        created_at=doc.created_at,
    )


@router.get("", response_model=list[KnowledgeDocumentOut])
async def list_documents(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[KnowledgeDocumentOut]:
    docs = (
        await db.execute(
            select(KnowledgeDocument)
            .where(KnowledgeDocument.organization_id == ctx.organization.id)
            .order_by(KnowledgeDocument.created_at.desc())
        )
    ).scalars().all()
    visible = [
        d for d in docs if not (d.permissions == "private" and d.user_id != ctx.user.id)
    ]
    return [
        KnowledgeDocumentOut(
            id=d.id,
            title=d.title,
            filename=d.filename,
            content_type=d.content_type,
            summary=d.summary,
            chunk_count=d.chunk_count,
            status=d.status,
            permissions=d.permissions,
            created_at=d.created_at,
        )
        for d in visible
    ]


@router.post("", response_model=KnowledgeDocumentOut, status_code=status.HTTP_201_CREATED)
async def create_document(
    payload: KnowledgeDocumentCreate,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> KnowledgeDocumentOut:
    return await _ingest_document(
        db,
        ctx=ctx,
        title=payload.title,
        filename=payload.filename,
        content_type=payload.content_type,
        raw_content=payload.raw_content,
        permissions=payload.permissions,
    )


@router.post("/upload", response_model=KnowledgeDocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    permissions: str = Form(default="organization"),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> KnowledgeDocumentOut:
    raw_bytes = await file.read()
    try:
        text_content = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text_content = raw_bytes.decode("latin-1", errors="ignore")

    return await _ingest_document(
        db,
        ctx=ctx,
        title=title or (file.filename or "Uploaded Document"),
        filename=file.filename or "uploaded.txt",
        content_type=file.content_type or "text/plain",
        raw_content=text_content,
        permissions=permissions,
    )


@router.get("/search", response_model=list[KnowledgeSearchResult])
async def search_documents(
    q: str,
    limit: int = 6,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[KnowledgeSearchResult]:
    hits = await search_knowledge_chunks(
        db,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        query=q,
        limit=limit,
    )
    return [
        KnowledgeSearchResult(
            document_id=doc.id,
            document_title=doc.title,
            chunk_index=emb.chunk_index,
            chunk_text=emb.chunk_text,
            similarity=score,
        )
        for emb, doc, score in hits
    ]


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    doc = (
        await db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.id == document_id,
                KnowledgeDocument.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if doc is None:
        raise NotFoundException("Knowledge document not found")
    if doc.user_id != ctx.user.id and ctx.membership.role not in {"org_owner", "org_admin"}:
        raise ForbiddenException("Insufficient permissions to delete document")
    await db.delete(doc)
    await db.commit()
    return {"message": "Knowledge document deleted"}
