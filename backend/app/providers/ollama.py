"""Async Ollama client — detection, model listing, generation, structured JSON.

The client never assumes Ollama is up. Every call degrades to a typed error the UI can
render honestly (see ``OllamaError``) rather than a silent fallback.
"""

from __future__ import annotations

import json
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

import httpx

from ..config import get_settings


class OllamaError(Exception):
    """Raised for any Ollama failure, carrying a user-facing hint."""

    def __init__(self, message: str, *, kind: str = "unknown", hint: str = ""):
        super().__init__(message)
        self.kind = kind  # not_running | model_missing | timeout | bad_output | unknown
        self.hint = hint


@dataclass
class OllamaModel:
    name: str
    size: int = 0
    family: str = ""
    parameter_size: str = ""
    quantization: str = ""


@dataclass
class OllamaStatus:
    running: bool
    base_url: str
    version: str | None = None
    error: str | None = None
    models: list[OllamaModel] = field(default_factory=list)


class OllamaClient:
    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or get_settings().ollama_base_url).rstrip("/")

    # --- detection ---------------------------------------------------------
    async def status(self) -> OllamaStatus:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                ver = await client.get(f"{self.base_url}/api/version")
                ver.raise_for_status()
                version = ver.json().get("version")
                models = await self._list_models(client)
            return OllamaStatus(running=True, base_url=self.base_url, version=version, models=models)
        except (httpx.ConnectError, httpx.ConnectTimeout):
            return OllamaStatus(
                running=False, base_url=self.base_url,
                error="Could not reach Ollama. Is it running? Try `ollama serve`.",
            )
        except Exception as exc:  # noqa: BLE001
            return OllamaStatus(running=False, base_url=self.base_url, error=str(exc))

    async def list_models(self) -> list[OllamaModel]:
        async with httpx.AsyncClient(timeout=6.0) as client:
            return await self._list_models(client)

    async def _list_models(self, client: httpx.AsyncClient) -> list[OllamaModel]:
        resp = await client.get(f"{self.base_url}/api/tags")
        resp.raise_for_status()
        out: list[OllamaModel] = []
        for m in resp.json().get("models", []):
            details = m.get("details", {}) or {}
            out.append(
                OllamaModel(
                    name=m.get("name", ""),
                    size=m.get("size", 0),
                    family=details.get("family", ""),
                    parameter_size=details.get("parameter_size", ""),
                    quantization=details.get("quantization_level", ""),
                )
            )
        return out

    async def has_any_model(self) -> bool:
        try:
            return len(await self.list_models()) > 0
        except Exception:  # noqa: BLE001
            return False

    # --- generation --------------------------------------------------------
    async def generate(
        self,
        model: str,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float = 0.2,
        num_ctx: int = 8192,
        json_format: bool = False,
        images: list[str] | None = None,
        timeout: int | None = None,
    ) -> str:
        settings = get_settings()
        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature, "num_ctx": num_ctx},
        }
        if system:
            payload["system"] = system
        if json_format:
            payload["format"] = "json"
        if images:  # base64-encoded images for a multimodal model (e.g. moondream)
            payload["images"] = images
        try:
            async with httpx.AsyncClient(timeout=timeout or settings.request_timeout) as client:
                resp = await client.post(f"{self.base_url}/api/generate", json=payload)
                if resp.status_code == 404:
                    raise OllamaError(
                        f"Model '{model}' is not installed.",
                        kind="model_missing",
                        hint=f"Run: ollama pull {model}",
                    )
                resp.raise_for_status()
                return resp.json().get("response", "")
        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            raise OllamaError(
                "Ollama is not reachable.", kind="not_running",
                hint="Start it with `ollama serve`.",
            ) from exc
        except httpx.ReadTimeout as exc:
            raise OllamaError(
                f"Model '{model}' timed out.", kind="timeout",
                hint="Try a smaller model or increase the timeout in Settings.",
            ) from exc

    async def generate_json(
        self,
        model: str,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float = 0.1,
        num_ctx: int = 8192,
        images: list[str] | None = None,
        timeout: int | None = None,
    ) -> Any:
        raw = await self.generate(
            model, prompt, system=system, temperature=temperature,
            num_ctx=num_ctx, json_format=True, images=images, timeout=timeout,
        )
        return _extract_json(raw)

    async def stream(
        self,
        model: str,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float = 0.2,
        num_ctx: int = 8192,
        timeout: int | None = None,
    ) -> AsyncIterator[str]:
        settings = get_settings()
        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "stream": True,
            "options": {"temperature": temperature, "num_ctx": num_ctx},
        }
        if system:
            payload["system"] = system
        async with httpx.AsyncClient(timeout=timeout or settings.request_timeout) as client:
            async with client.stream("POST", f"{self.base_url}/api/generate", json=payload) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        chunk = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    token = chunk.get("response", "")
                    if token:
                        yield token
                    if chunk.get("done"):
                        break


_JSON_BLOCK = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def _extract_json(text: str) -> Any:
    """Best-effort JSON extraction tolerant of code fences and prose."""
    text = text.strip()
    if not text:
        raise OllamaError("Model returned empty output.", kind="bad_output")
    # Direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Fenced block
    m = _JSON_BLOCK.search(text)
    if m:
        try:
            return json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            pass
    # First balanced object/array
    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        end = text.rfind(closer)
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise OllamaError(
        "Model did not return valid JSON.", kind="bad_output",
        hint="Retry, lower temperature, or pick a stronger model.",
    )
