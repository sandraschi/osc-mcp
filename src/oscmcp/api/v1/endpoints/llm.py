"""Local LLM API: model discovery and chat through Ollama or LM Studio.

The dashboard asks this backend rather than the engines directly: Ollama answers the
installed app's origin (http://tauri.localhost) with HTTP 403. Both engines speak the
OpenAI-compatible /v1 API.
"""

import asyncio
from typing import Any, Literal

import aiohttp
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(tags=["llm"], prefix="/llm")

ENGINES = {"ollama": "http://127.0.0.1:11434", "lm_studio": "http://127.0.0.1:1234"}
Provider = Literal["ollama", "lm_studio"]

_PROBE_TIMEOUT = aiohttp.ClientTimeout(total=3)
_CHAT_TIMEOUT = aiohttp.ClientTimeout(total=300)  # a cold local model can take minutes to load


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    provider: Provider = "ollama"
    model: str | None = None


async def _models(provider: str) -> list[str] | None:
    """Chat models the engine offers, or None when it does not answer."""
    try:
        async with (
            aiohttp.ClientSession(timeout=_PROBE_TIMEOUT) as session,
            session.get(f"{ENGINES[provider]}/v1/models") as response,
        ):
            response.raise_for_status()
            data = await response.json()
    except (aiohttp.ClientError, TimeoutError):
        return None
    return [m["id"] for m in data.get("data") or [] if "embed" not in m["id"].lower()]


@router.get("/discover")
async def discover_llm() -> dict[str, Any]:
    """Report which local LLM engines are answering."""
    found = await asyncio.gather(*(_models(p) for p in ENGINES))
    return {
        "providers": {
            p: {"status": "not_detected" if models is None else "detected", "base_url": ENGINES[p]}
            for p, models in zip(ENGINES, found, strict=True)
        }
    }


@router.get("/providers")
async def list_providers() -> dict[str, list[dict[str, str]]]:
    """Chat models per engine; an engine that is not running has an empty list."""
    found = await asyncio.gather(*(_models(p) for p in ENGINES))
    return {p: [{"name": m} for m in models or []] for p, models in zip(ENGINES, found, strict=True)}


@router.post("/chat")
async def chat(request: ChatRequest) -> dict[str, str]:
    """Send the conversation to a local model and return its reply."""
    model = request.model
    if not model:
        models = await _models(request.provider)
        if not models:
            raise HTTPException(503, f"No chat model available: {request.provider} is not running or has no models")
        model = models[0]

    payload = {"model": model, "messages": [m.model_dump() for m in request.messages], "stream": False}
    try:
        async with (
            aiohttp.ClientSession(timeout=_CHAT_TIMEOUT) as session,
            session.post(f"{ENGINES[request.provider]}/v1/chat/completions", json=payload) as response,
        ):
            if response.status != 200:
                raise HTTPException(502, f"{request.provider} ({model}): {(await response.text())[:300]}")
            data = await response.json()
    except aiohttp.ClientConnectorError as e:
        raise HTTPException(503, f"{request.provider} is not running") from e
    except (aiohttp.ClientError, TimeoutError) as e:
        raise HTTPException(502, f"{request.provider} ({model}): {e or 'timed out'}") from e
    return {"response": data["choices"][0]["message"]["content"] or "", "provider": request.provider, "model": model}
