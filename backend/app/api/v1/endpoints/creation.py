"""Creation Studio endpoints: AI artifact generation and ZIP download."""

import io
import json
import re
import zipfile

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NotFoundException, ProviderNotConfiguredException
from app.dependencies.auth import AuthContext, get_auth_context
from app.integrations.ai_providers import generate_ai_response
from app.models.lab import CreationArtifact
from app.schemas.lab import CreationFileOut, CreationOut, CreationRequest
from app.services.audit_service import record_usage

router = APIRouter(prefix="/creation", tags=["Creation Studio"])


def _parse_files_from_ai(raw_text: str, title: str, creation_type: str) -> list[dict]:
    """Parse JSON file array or fenced code blocks from AI output cleanly."""
    cleaned = raw_text.strip()
    json_match = re.search(r"```json\s*(\[.*?\])\s*```", cleaned, re.DOTALL)
    candidate = json_match.group(1) if json_match else cleaned
    if candidate.startswith("["):
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, list) and all(
                isinstance(x, dict) and "path" in x and "content" in x for x in parsed
            ):
                return [
                    {
                        "path": str(x["path"]).lstrip("/"),
                        "language": str(x.get("language", "text")),
                        "content": str(x["content"]),
                    }
                    for x in parsed
                ]
        except Exception:
            pass

    ext_map = {
        "website": "html",
        "code": "python",
        "architecture": "md",
        "documentation": "md",
        "report": "md",
        "workflow": "yaml",
        "project_plan": "md",
    }
    ext = ext_map.get(creation_type, "md")
    safe_name = re.sub(r"[^a-z0-9_-]+", "-", title.lower()).strip("-") or "artifact"
    return [
        {
            "path": f"{safe_name}.{ext}",
            "language": ext,
            "content": cleaned,
        }
    ]


def _serialize_creation(item: CreationArtifact) -> CreationOut:
    return CreationOut(
        id=item.id,
        creation_type=item.creation_type,
        title=item.title,
        prompt=item.prompt,
        files=[CreationFileOut(**f) for f in item.files],
        summary=item.summary,
        provider=item.provider,
        model=item.model,
        deployment_status=item.deployment_status,
        file_count=item.file_count,
        created_at=item.created_at,
    )


@router.get("", response_model=list[CreationOut])
async def list_creations(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[CreationOut]:
    rows = (
        await db.execute(
            select(CreationArtifact)
            .where(CreationArtifact.organization_id == ctx.organization.id)
            .order_by(CreationArtifact.created_at.desc())
        )
    ).scalars().all()
    return [_serialize_creation(r) for r in rows]


@router.post("", response_model=CreationOut, status_code=status.HTTP_201_CREATED)
async def generate_creation(
    payload: CreationRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> CreationOut:
    sys_prompt = (
        "You are the NEXORA Coding & Creation Studio Agent. "
        "Generate production-quality files for the requested deliverable. "
        "Return ONLY a JSON array inside ```json ... ``` where each object has keys: "
        '"path", "language", "content". Never claim the artifact has been deployed.'
    )
    user_prompt = (
        f"Creation Type: {payload.creation_type}\n"
        f"Title: {payload.title}\n"
        f"Tech Stack / Constraints: {payload.tech_stack or 'Standard modern stack'}\n"
        f"Specification:\n{payload.prompt}"
    )

    ai_resp = await generate_ai_response(
        db,
        organization_id=ctx.organization.id,
        system_prompt=sys_prompt,
        user_prompt=user_prompt,
    )
    if not ai_resp.configured:
        raise ProviderNotConfiguredException(ai_resp.content)
    if ai_resp.error:
        raise ProviderNotConfiguredException(ai_resp.content)

    files = _parse_files_from_ai(ai_resp.content, payload.title, payload.creation_type)
    artifact = CreationArtifact(
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        creation_type=payload.creation_type,
        title=payload.title.strip(),
        prompt=payload.prompt.strip(),
        files=files,
        summary=f"Generated {len(files)} file(s) via {ai_resp.provider} ({ai_resp.model}). Not deployed.",
        provider=ai_resp.provider,
        model=ai_resp.model,
        deployment_status="not_deployed",
        file_count=len(files),
    )
    db.add(artifact)
    await record_usage(
        db,
        organization_id=ctx.organization.id,
        user_id=ctx.user.id,
        event_type="creation",
        provider=ai_resp.provider,
        model=ai_resp.model,
        input_tokens=ai_resp.input_tokens,
        output_tokens=ai_resp.output_tokens,
    )
    await db.commit()
    await db.refresh(artifact)
    return _serialize_creation(artifact)


@router.get("/{creation_id}/download")
async def download_creation_zip(
    creation_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> Response:
    artifact = (
        await db.execute(
            select(CreationArtifact).where(
                CreationArtifact.id == creation_id,
                CreationArtifact.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if artifact is None:
        raise NotFoundException("Creation artifact not found")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_obj in artifact.files:
            zf.writestr(file_obj["path"], file_obj["content"])

    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="nexora-{artifact.id[:8]}.zip"'
        },
    )


@router.delete("/{creation_id}")
async def delete_creation(
    creation_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    artifact = (
        await db.execute(
            select(CreationArtifact).where(
                CreationArtifact.id == creation_id,
                CreationArtifact.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if artifact is None:
        raise NotFoundException("Creation artifact not found")
    await db.delete(artifact)
    await db.commit()
    return {"message": "Creation artifact deleted"}
