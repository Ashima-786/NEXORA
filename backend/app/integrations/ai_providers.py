"""Provider-independent AI integration supporting Gemini, OpenAI, and Ollama."""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.core.security import decrypt_secret, encrypt_secret, mask_secret
from app.models.automation import ConnectedIntegration
from app.schemas.automation import ProviderConfigOut, ProviderConfigUpsert, ProviderHealthOut

logger = get_logger(__name__)

SUPPORTED_PROVIDERS = {
    "gemini": {
        "display_name": "Google Gemini",
        "default_model": settings.GEMINI_MODEL,
        "default_base_url": None,
    },
    "openai": {
        "display_name": "OpenAI",
        "default_model": settings.OPENAI_MODEL,
        "default_base_url": None,
    },
    "ollama": {
        "display_name": "Ollama (Local Models)",
        "default_model": settings.OLLAMA_MODEL,
        "default_base_url": settings.OLLAMA_BASE_URL,
    },
}


@dataclass
class ResolvedProvider:
    provider_name: str
    model: str
    api_key: str
    base_url: str | None
    source: str
    is_configured: bool


@dataclass
class AIResponse:
    configured: bool
    provider: str | None
    model: str | None
    content: str
    input_tokens: int = 0
    output_tokens: int = 0
    error: str | None = None


def _env_credentials(provider_name: str) -> tuple[str, str | None, str]:
    if provider_name == "gemini":
        return settings.GEMINI_API_KEY.strip(), None, settings.GEMINI_MODEL
    if provider_name == "openai":
        return settings.OPENAI_API_KEY.strip(), None, settings.OPENAI_MODEL
    if provider_name == "ollama":
        return "", settings.OLLAMA_BASE_URL.strip(), settings.OLLAMA_MODEL
    return "", None, ""


async def list_provider_configs(
    db: AsyncSession, organization_id: str
) -> list[ProviderConfigOut]:
    rows = (
        await db.execute(
            select(ConnectedIntegration).where(
                ConnectedIntegration.organization_id == organization_id,
                ConnectedIntegration.category == "ai_provider",
            )
        )
    ).scalars().all()
    by_name = {r.provider_name: r for r in rows}

    results: list[ProviderConfigOut] = []
    for name, meta in SUPPORTED_PROVIDERS.items():
        row = by_name.get(name)
        env_key, env_url, env_model = _env_credentials(name)

        if row is not None:
            raw_key = decrypt_secret(row.encrypted_api_key)
            effective_key = raw_key or env_key
            effective_url = row.base_url or env_url
            is_configured = (
                bool(effective_key)
                if name in {"gemini", "openai"}
                else bool(effective_url and row.is_enabled)
            )
            results.append(
                ProviderConfigOut(
                    id=row.id,
                    provider_name=name,
                    display_name=row.display_name,
                    is_enabled=row.is_enabled,
                    is_default=row.is_default,
                    is_configured=is_configured,
                    masked_key=mask_secret(effective_key),
                    base_url=effective_url,
                    default_model=row.default_model or env_model,
                    health_status=row.health_status if is_configured else "unconfigured",
                    last_checked_at=row.last_checked_at,
                    source="database" if raw_key or row.base_url else "environment",
                )
            )
        else:
            is_configured = bool(env_key) if name in {"gemini", "openai"} else False
            results.append(
                ProviderConfigOut(
                    id=None,
                    provider_name=name,
                    display_name=meta["display_name"],
                    is_enabled=True,
                    is_default=(name == settings.DEFAULT_AI_PROVIDER),
                    is_configured=is_configured,
                    masked_key=mask_secret(env_key),
                    base_url=env_url,
                    default_model=env_model,
                    health_status="configured" if is_configured else "unconfigured",
                    last_checked_at=None,
                    source="environment" if is_configured else "unconfigured",
                )
            )
    return results


async def upsert_provider_config(
    db: AsyncSession,
    *,
    organization_id: str,
    user_id: str,
    payload: ProviderConfigUpsert,
) -> ProviderConfigOut:
    meta = SUPPORTED_PROVIDERS[payload.provider_name]
    existing = (
        await db.execute(
            select(ConnectedIntegration).where(
                ConnectedIntegration.organization_id == organization_id,
                ConnectedIntegration.provider_name == payload.provider_name,
            )
        )
    ).scalar_one_or_none()

    if payload.is_default:
        others = (
            await db.execute(
                select(ConnectedIntegration).where(
                    ConnectedIntegration.organization_id == organization_id,
                    ConnectedIntegration.category == "ai_provider",
                )
            )
        ).scalars().all()
        for other in others:
            other.is_default = False

    if existing is None:
        existing = ConnectedIntegration(
            organization_id=organization_id,
            configured_by_user_id=user_id,
            category="ai_provider",
            provider_name=payload.provider_name,
            display_name=meta["display_name"],
            is_enabled=payload.is_enabled,
            is_default=payload.is_default,
            encrypted_api_key=encrypt_secret(payload.api_key.strip())
            if payload.api_key
            else "",
            base_url=payload.base_url or meta["default_base_url"],
            default_model=payload.default_model or meta["default_model"],
            health_status="configured"
            if (payload.api_key or payload.provider_name == "ollama")
            else "unconfigured",
        )
        db.add(existing)
    else:
        existing.configured_by_user_id = user_id
        existing.is_enabled = payload.is_enabled
        existing.is_default = payload.is_default
        if payload.api_key is not None and payload.api_key.strip():
            existing.encrypted_api_key = encrypt_secret(payload.api_key.strip())
        if payload.base_url is not None:
            existing.base_url = payload.base_url.strip() or None
        if payload.default_model is not None:
            existing.default_model = payload.default_model.strip() or meta["default_model"]
        raw_key = decrypt_secret(existing.encrypted_api_key)
        env_key, _, _ = _env_credentials(payload.provider_name)
        has_creds = bool(raw_key or env_key) if payload.provider_name != "ollama" else bool(existing.base_url)
        existing.health_status = "configured" if has_creds else "unconfigured"

    await db.commit()
    configs = await list_provider_configs(db, organization_id)
    for cfg in configs:
        if cfg.provider_name == payload.provider_name:
            return cfg
    raise RuntimeError("Failed to reload provider configuration")


async def resolve_provider(
    db: AsyncSession,
    organization_id: str,
    preferred_provider: str | None = None,
    preferred_model: str | None = None,
) -> ResolvedProvider | None:
    """Resolve an active, configured AI provider with optional fallback."""
    rows = (
        await db.execute(
            select(ConnectedIntegration).where(
                ConnectedIntegration.organization_id == organization_id,
                ConnectedIntegration.category == "ai_provider",
            )
        )
    ).scalars().all()
    by_name = {r.provider_name: r for r in rows}

    order: list[str] = []
    if preferred_provider and preferred_provider in SUPPORTED_PROVIDERS:
        order.append(preferred_provider)
    for r in rows:
        if r.is_default and r.provider_name not in order:
            order.append(r.provider_name)
    if settings.DEFAULT_AI_PROVIDER not in order:
        order.append(settings.DEFAULT_AI_PROVIDER)
    for name in SUPPORTED_PROVIDERS:
        if name not in order:
            order.append(name)

    for name in order:
        row = by_name.get(name)
        if row is not None and not row.is_enabled:
            continue
        env_key, env_url, env_model = _env_credentials(name)
        raw_key = decrypt_secret(row.encrypted_api_key) if row else ""
        api_key = raw_key or env_key
        base_url = (row.base_url if row else None) or env_url
        model = preferred_model or (row.default_model if row else None) or env_model

        if name in {"gemini", "openai"} and api_key:
            return ResolvedProvider(
                provider_name=name,
                model=model,
                api_key=api_key,
                base_url=base_url,
                source="database" if raw_key else "environment",
                is_configured=True,
            )
        if name == "ollama" and row is not None and base_url and row.is_enabled:
            return ResolvedProvider(
                provider_name="ollama",
                model=model,
                api_key="",
                base_url=base_url,
                source="database",
                is_configured=True,
            )
    return None


async def check_provider_health(
    db: AsyncSession, organization_id: str, provider_name: str
) -> ProviderHealthOut:
    now = datetime.now(timezone.utc)
    resolved = await resolve_provider(db, organization_id, preferred_provider=provider_name)
    if resolved is None or resolved.provider_name != provider_name:
        return ProviderHealthOut(
            provider_name=provider_name,
            status="unconfigured",
            configured=False,
            model=SUPPORTED_PROVIDERS[provider_name]["default_model"],
            detail=f"{SUPPORTED_PROVIDERS[provider_name]['display_name']} is not configured. Add an API key or endpoint in Settings.",
            checked_at=now,
        )

    status_str = "healthy"
    detail = f"{SUPPORTED_PROVIDERS[provider_name]['display_name']} is configured and reachable."
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            if provider_name == "ollama":
                resp = await client.get(f"{resolved.base_url.rstrip('/')}/api/tags")
                resp.raise_for_status()
                detail = f"Ollama reachable at {resolved.base_url} (model: {resolved.model})."
            elif provider_name == "openai":
                resp = await client.get(
                    "https://api.openai.com/v1/models",
                    headers={"Authorization": f"Bearer {resolved.api_key}"},
                )
                resp.raise_for_status()
            elif provider_name == "gemini":
                resp = await client.get(
                    "https://generativelanguage.googleapis.com/v1beta/models",
                    params={"key": resolved.api_key},
                )
                resp.raise_for_status()
    except Exception as exc:
        status_str = "error"
        detail = f"Provider check failed: {exc}"

    row = (
        await db.execute(
            select(ConnectedIntegration).where(
                ConnectedIntegration.organization_id == organization_id,
                ConnectedIntegration.provider_name == provider_name,
            )
        )
    ).scalar_one_or_none()
    if row is not None:
        row.health_status = status_str
        row.last_checked_at = now
        await db.commit()

    return ProviderHealthOut(
        provider_name=provider_name,
        status=status_str,
        configured=True,
        model=resolved.model,
        detail=detail,
        checked_at=now,
    )


def _build_chat_model(provider: ResolvedProvider, temperature: float = 0.3) -> Any:
    if provider.provider_name == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=provider.model,
            google_api_key=provider.api_key,
            temperature=temperature,
            timeout=settings.AI_REQUEST_TIMEOUT_SECONDS,
        )
    if provider.provider_name == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=provider.model,
            api_key=provider.api_key,
            temperature=temperature,
            timeout=settings.AI_REQUEST_TIMEOUT_SECONDS,
        )
    if provider.provider_name == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=provider.model,
            base_url=provider.base_url or settings.OLLAMA_BASE_URL,
            temperature=temperature,
        )
    raise ValueError(f"Unsupported provider: {provider.provider_name}")


def _to_langchain_messages(
    system_prompt: str,
    user_prompt: str,
    history: list[dict[str, str]] | None = None,
) -> list[Any]:
    msgs: list[Any] = [SystemMessage(content=system_prompt)]
    for item in history or []:
        role = item.get("role", "user")
        content = item.get("content", "")
        if role == "assistant":
            msgs.append(AIMessage(content=content))
        elif role == "user":
            msgs.append(HumanMessage(content=content))
    msgs.append(HumanMessage(content=user_prompt))
    return msgs


async def generate_ai_response(
    db: AsyncSession,
    *,
    organization_id: str,
    system_prompt: str,
    user_prompt: str,
    history: list[dict[str, str]] | None = None,
    preferred_provider: str | None = None,
    preferred_model: str | None = None,
    temperature: float = 0.3,
) -> AIResponse:
    """Invoke a configured LLM provider; never fabricates AI responses if unconfigured."""
    resolved = await resolve_provider(
        db,
        organization_id,
        preferred_provider=preferred_provider,
        preferred_model=preferred_model,
    )
    if resolved is None:
        return AIResponse(
            configured=False,
            provider=None,
            model=None,
            content=(
                "No AI model provider is currently configured for this workspace. "
                "Please configure Google Gemini, OpenAI, or a local Ollama endpoint in "
                "Settings → AI Providers (or set GEMINI_API_KEY / OPENAI_API_KEY / OLLAMA_BASE_URL "
                "in your environment) to execute live LLM inference."
            ),
        )

    try:
        llm = _build_chat_model(resolved, temperature=temperature)
        messages = _to_langchain_messages(system_prompt, user_prompt, history)
        result = await llm.ainvoke(messages)
        content = str(result.content) if hasattr(result, "content") else str(result)
        usage_meta = getattr(result, "usage_metadata", None) or {}
        in_tok = int(usage_meta.get("input_tokens") or max(1, len(user_prompt) // 4))
        out_tok = int(usage_meta.get("output_tokens") or max(1, len(content) // 4))
        return AIResponse(
            configured=True,
            provider=resolved.provider_name,
            model=resolved.model,
            content=content,
            input_tokens=in_tok,
            output_tokens=out_tok,
        )
    except Exception as exc:
        logger.warning("AI provider %s failed: %s", resolved.provider_name, exc)
        return AIResponse(
            configured=True,
            provider=resolved.provider_name,
            model=resolved.model,
            content=(
                f"Configured AI provider ({resolved.provider_name} / {resolved.model}) "
                f"encountered an error during execution: {exc}"
            ),
            error=str(exc),
        )


async def stream_ai_tokens(
    db: AsyncSession,
    *,
    organization_id: str,
    system_prompt: str,
    user_prompt: str,
    history: list[dict[str, str]] | None = None,
    preferred_provider: str | None = None,
    preferred_model: str | None = None,
) -> AsyncIterator[str]:
    """Stream text chunks from a configured LLM provider."""
    resolved = await resolve_provider(
        db,
        organization_id,
        preferred_provider=preferred_provider,
        preferred_model=preferred_model,
    )
    if resolved is None:
        yield (
            "No AI model provider is configured for this workspace. "
            "Configure Gemini, OpenAI, or Ollama in Settings → AI Providers."
        )
        return

    try:
        llm = _build_chat_model(resolved)
        messages = _to_langchain_messages(system_prompt, user_prompt, history)
        async for chunk in llm.astream(messages):
            text = getattr(chunk, "content", "")
            if text:
                yield str(text)
    except Exception as exc:
        yield f"\n[Provider Error ({resolved.provider_name}): {exc}]"
