"""Provider-neutral LLM access through the OpenAI-compatible chat completions API.

One adapter covers the free options used by this project: Google Gemini's
OpenAI-compatible endpoint, Groq, OpenRouter and a local Ollama server.

Every live exchange can be appended to a JSONL recording. ``ReplayClient`` serves
recorded responses by request hash, so experiments are re-runnable offline. A
replayed response is the recorded output of a real call; it is never invented.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, Sequence

from ..jsonl_tail import repair_tail

PRESETS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "ollama": "http://127.0.0.1:11434/v1",
}


MAX_REPLY_BYTES = 2 * 1024 * 1024


class LLMError(RuntimeError):
    pass


@dataclass(frozen=True)
class Message:
    role: str
    content: str


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    request_hash: str
    latency_seconds: float
    usage: dict[str, Any]
    replayed: bool = False


class ChatClient(Protocol):
    model: str

    def complete(self, messages: Sequence[Message], *, temperature: float = 0.0) -> Completion: ...


def request_hash(model: str, messages: Sequence[Message], temperature: float) -> str:
    canonical = json.dumps(
        {
            "model": model,
            "temperature": temperature,
            "messages": [[m.role, m.content] for m in messages],
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class OpenAICompatibleClient:
    """Live client. The API key is read from the environment, never logged."""

    def __init__(
        self,
        model: str,
        *,
        base_url: str,
        api_key: str | None = None,
        timeout: float = 120.0,
        recording_path: Path | None = None,
        max_retries: int = 3,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._api_key = api_key
        self.timeout = timeout
        self.recording_path = recording_path
        self.max_retries = max_retries
        # Free tiers limit requests per minute; space calls out (seconds, 0 = off).
        self.min_interval = float(os.environ.get("DRIFTWATCH_LLM_MIN_INTERVAL", "0") or 0)
        self._last_call = 0.0

    @classmethod
    def from_env(cls, recording_path: Path | None = None) -> "OpenAICompatibleClient":
        provider = os.environ.get("DRIFTWATCH_LLM_PROVIDER", "").lower()
        base_url = os.environ.get("DRIFTWATCH_LLM_BASE_URL") or PRESETS.get(provider)
        model = os.environ.get("DRIFTWATCH_LLM_MODEL")
        if not base_url or not model:
            raise LLMError(
                "set DRIFTWATCH_LLM_PROVIDER (gemini|groq|openrouter|ollama) or "
                "DRIFTWATCH_LLM_BASE_URL, and DRIFTWATCH_LLM_MODEL"
            )
        return cls(
            model,
            base_url=base_url,
            api_key=os.environ.get("DRIFTWATCH_LLM_API_KEY"),
            recording_path=recording_path,
        )

    def complete(self, messages: Sequence[Message], *, temperature: float = 0.0) -> Completion:
        body = json.dumps(
            {
                "model": self.model,
                "temperature": temperature,
                "messages": [{"role": m.role, "content": m.content} for m in messages],
            }
        ).encode("utf-8")
        headers = {"Content-Type": "application/json", "User-Agent": "driftwatch-research/0.1"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        digest = request_hash(self.model, messages, temperature)
        wait = self.min_interval - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        self._last_call = time.monotonic()
        delay = 2.0
        for attempt in range(self.max_retries + 1):
            started = time.monotonic()
            request = urllib.request.Request(
                f"{self.base_url}/chat/completions", data=body, headers=headers, method="POST"
            )
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:  # noqa: S310
                    raw = response.read(MAX_REPLY_BYTES + 1)
                if len(raw) > MAX_REPLY_BYTES:
                    raise LLMError("provider reply too large")
                payload = json.loads(raw.decode("utf-8"))
                if not isinstance(payload, dict):
                    raise LLMError("unexpected provider response shape")
                break
            except urllib.error.HTTPError as exc:
                retryable = exc.code in {429, 500, 502, 503, 504}
                delay = max(delay, 20.0) if exc.code == 429 else delay
                if not retryable or attempt == self.max_retries:
                    raise LLMError(f"HTTP {exc.code} from provider") from exc
            except (OSError, http.client.HTTPException) as exc:  # URLError/timeouts are OSError
                if attempt == self.max_retries:
                    raise LLMError(f"provider unreachable: {exc}") from exc
            except ValueError as exc:  # non-JSON body (e.g. a proxy error page)
                raise LLMError(f"provider returned invalid JSON: {exc}") from exc
            time.sleep(delay)
            delay *= 2
        try:
            text = payload["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("unexpected provider response shape") from exc
        completion = Completion(
            text=text,
            model=str(payload.get("model") or self.model),
            request_hash=digest,
            latency_seconds=round(time.monotonic() - started, 3),
            usage=dict(payload.get("usage") or {}),
        )
        if self.recording_path is not None:
            _append_recording(self.recording_path, self.model, temperature, messages, completion)
        return completion


class ReplayClient:
    """Serves previously recorded real completions; fails loudly on a cache miss."""

    def __init__(self, recording_path: Path, model: str) -> None:
        self.model = model
        self._records: dict[str, dict[str, Any]] = {}
        lines = recording_path.read_bytes().split(b"\n")
        for number, raw in enumerate(lines):
            if not raw.strip():
                continue
            try:
                record = json.loads(raw.decode("utf-8"))
            except ValueError:
                if number == len(lines) - 1:  # torn last line after a hard stop: a cache miss later
                    continue
                raise
            self._records[record["request_hash"]] = record

    def complete(self, messages: Sequence[Message], *, temperature: float = 0.0) -> Completion:
        digest = request_hash(self.model, messages, temperature)
        record = self._records.get(digest)
        if record is None:
            raise LLMError(f"no recorded completion for request {digest[:12]}")
        return Completion(
            text=record["response_text"],
            model=record["response_model"],
            request_hash=digest,
            latency_seconds=record["latency_seconds"],
            usage=record.get("usage", {}),
            replayed=True,
        )


def _append_recording(
    path: Path,
    model: str,
    temperature: float,
    messages: Sequence[Message],
    completion: Completion,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "request_hash": completion.request_hash,
        "requested_model": model,
        "response_model": completion.model,
        "temperature": temperature,
        "messages": [{"role": m.role, "content": m.content} for m in messages],
        "response_text": completion.text,
        "latency_seconds": completion.latency_seconds,
        "usage": completion.usage,
        "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    repair_tail(path)  # never glue a record onto a line torn by an earlier hard stop
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


class FallbackClient:
    """Tries several providers in order; the Completion records which model answered.

    For the PRODUCT only (so a free-tier quota never blocks a user). Research runs use
    one fixed model per method and must not use this class.
    """

    def __init__(self, clients: Sequence[ChatClient]) -> None:
        if not clients:
            raise LLMError("no LLM provider configured")
        self.clients = list(clients)
        self.model = "fallback:" + ",".join(c.model for c in self.clients)

    def complete(self, messages: Sequence[Message], *, temperature: float = 0.0) -> Completion:
        errors = []
        for client in self.clients:
            try:
                return client.complete(messages, temperature=temperature)
            except LLMError as exc:
                errors.append(f"{client.model}: {exc}")
        raise LLMError("all providers failed: " + "; ".join(errors))


def product_client_from_env(recording_path: Path | None = None) -> ChatClient:
    """Primary provider from DRIFTWATCH_LLM_*, then DRIFTWATCH_LLM_FALLBACKS.

    DRIFTWATCH_LLM_FALLBACKS is a comma list of provider:model, e.g.
    "groq:openai/gpt-oss-120b,ollama:llama3.1:8b". Keys: GROQ_API_KEY,
    OPENROUTER_API_KEY; Ollama needs none (DRIFTWATCH_OLLAMA_URL overrides its URL).
    """

    if private_mode():
        # Private mode: only a local model; no text ever leaves this machine/network.
        local = os.environ.get("DRIFTWATCH_OLLAMA_URL") or PRESETS["ollama"]
        model = os.environ.get("DRIFTWATCH_PRIVATE_MODEL", "llama3.1:8b")
        return FallbackClient([OpenAICompatibleClient(model, base_url=local, recording_path=recording_path,
                                                      max_retries=1, timeout=600)])
    clients: list[ChatClient] = []
    try:
        clients.append(OpenAICompatibleClient.from_env(recording_path=recording_path))
    except LLMError:
        pass
    keys = {"groq": "GROQ_API_KEY", "openrouter": "OPENROUTER_API_KEY", "gemini": "DRIFTWATCH_LLM_API_KEY"}
    for entry in filter(None, (e.strip() for e in os.environ.get("DRIFTWATCH_LLM_FALLBACKS", "").split(","))):
        provider, _, model = entry.partition(":")
        base = os.environ.get("DRIFTWATCH_OLLAMA_URL") if provider == "ollama" else None
        base = base or PRESETS.get(provider)
        key = os.environ.get(keys.get(provider, ""), "") or None
        if base and model and (key or provider == "ollama"):
            clients.append(OpenAICompatibleClient(model, base_url=base, api_key=key,
                                                  recording_path=recording_path, max_retries=1))
    return FallbackClient(clients)


def private_mode() -> bool:
    """DRIFTWATCH_PRIVATE_MODE=true restricts the product to a local model."""

    return os.environ.get("DRIFTWATCH_PRIVATE_MODE", "").strip().lower() in {"1", "true", "yes", "on"}


def data_flow() -> dict:
    """What the product sends to language models, and what it never sends."""

    if private_mode():
        providers = [{"name": "ollama (local)", "url": os.environ.get("DRIFTWATCH_OLLAMA_URL") or PRESETS["ollama"]}]
    else:
        providers = []
        provider = os.environ.get("DRIFTWATCH_LLM_PROVIDER", "")
        if os.environ.get("DRIFTWATCH_LLM_MODEL"):
            providers.append({"name": provider or "custom", "model": os.environ.get("DRIFTWATCH_LLM_MODEL")})
        for entry in filter(None, (e.strip() for e in os.environ.get("DRIFTWATCH_LLM_FALLBACKS", "").split(","))):
            name, _, model = entry.partition(":")
            providers.append({"name": name, "model": model})
    return {
        "private_mode": private_mode(),
        "llm_providers": providers,
        "sent_to_llm": [
            "ADR text (to extract or infer assumptions)",
            "the assumption text and operator context (to draft a check)",
            "metric names and label names from the Prometheus catalogue",
        ],
        "never_sent_to_llm": [
            "runtime metric values (verdicts are computed locally by deterministic code)",
            "application source code",
            "credentials, tokens and API keys",
        ],
        "access": "read-only: GitHub (public repositories) and the Prometheus query API",
    }
