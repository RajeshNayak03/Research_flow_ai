"""Model gateway (D-30, D-32): Gemini free tier first, local Qwen via Ollama as fallback, through LiteLLM.

Privacy rule: private=True (prompt contains uploaded document text) goes to the local model only,
unless the project allows cloud (allow_cloud=True). Fallback never moves private text to the cloud.
"""
import json
import re
import time
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Callable

import litellm

from . import config

litellm.suppress_debug_info = True

LIGHT_PURPOSES = {"plan", "rewrite"}  # short, low-stakes calls go to the lighter Gemini model
_THINK = re.compile(r"<think>.*?</think>\s*", re.S)  # Qwen3 may emit its reasoning inline


class ModelUnavailable(Exception):
    """Every model in the route failed. str(e) lists the reason per model."""


@dataclass
class Target:
    provider: str  # "cloud" | "local"
    model: str


@dataclass
class Completion:
    text: str
    provider: str
    model: str
    fallback: bool = False
    fallback_reason: str = ""
    usage: dict = field(default_factory=dict)  # prompt_tokens, completion_tokens, total_tokens
    latency_ms: int = 0


_usage_sink: Callable[[dict], None] | None = None


def set_usage_sink(fn: Callable[[dict], None] | None) -> None:
    """Register fn(record) to persist one row per model attempt (the backend writes its Usage table)."""
    global _usage_sink
    _usage_sink = fn


def targets(private: bool = False, allow_cloud: bool = False, purpose: str = "general") -> list[Target]:
    local = Target("local", config.LOCAL_MODEL)
    if config.GEMINI_API_KEY and (not private or allow_cloud):
        model = config.CLOUD_LIGHT_MODEL if purpose in LIGHT_PURPOSES else config.CLOUD_MODEL
        return [Target("cloud", model), local]
    return [local]


def _kwargs(t: Target, json_mode: bool, max_tokens: int | None) -> dict:
    kw: dict[str, Any] = {"timeout": config.CLOUD_TIMEOUT if t.provider == "cloud" else config.LOCAL_TIMEOUT}
    if t.provider == "cloud":
        # LiteLLM retries 429/5xx/timeouts with backoff before we fall back to local
        kw |= {"api_key": config.GEMINI_API_KEY, "num_retries": config.CLOUD_RETRIES}
    else:
        kw |= {"api_base": config.OLLAMA_BASE, "num_ctx": config.LOCAL_NUM_CTX}
    if json_mode:
        kw["response_format"] = {"type": "json_object"}
        max_tokens = max_tokens or config.JSON_MAX_TOKENS  # litellm sends it to Ollama as num_predict
    if max_tokens:
        kw["max_tokens"] = max_tokens
    return kw


def _reason(t: Target, e: Exception) -> str:
    if t.provider == "cloud":
        if isinstance(e, litellm.RateLimitError):
            return "Gemini free limit reached"
        if isinstance(e, litellm.Timeout):
            return "Gemini timed out"
        return f"Gemini unavailable ({type(e).__name__})"
    return f"Local model failed ({type(e).__name__}: {str(e)[:120]}); is Ollama running and the model pulled?"


def _usage(resp) -> dict:
    u = getattr(resp, "usage", None)
    if not u:
        return {}
    return {k: getattr(u, k, 0) or 0 for k in ("prompt_tokens", "completion_tokens", "total_tokens")}


def _record(t: Target, purpose: str, start: float, usage: dict, fallback: bool, ok: bool, user_id: str | None) -> int:
    ms = int((time.monotonic() - start) * 1000)
    if _usage_sink:
        try:
            _usage_sink({"user_id": user_id, "kind": "chat", "purpose": purpose, "provider": t.provider,
                         "model": t.model, "latency_ms": ms, "fallback": fallback, "ok": ok, **usage})
        except Exception:  # a broken sink must not break the answer
            pass
    return ms


async def acomplete(messages: list[dict], *, purpose: str = "general", json_mode: bool = False,
                    max_tokens: int | None = None, private: bool = False, allow_cloud: bool = False,
                    user_id: str | None = None) -> Completion:
    errors: list[str] = []
    for i, t in enumerate(targets(private, allow_cloud, purpose)):
        start = time.monotonic()
        try:
            resp = await litellm.acompletion(model=t.model, messages=messages, **_kwargs(t, json_mode, max_tokens))
        except Exception as e:  # 429, timeout, connection refused, bad key: all mean "try the next model"
            _record(t, purpose, start, {}, i > 0, False, user_id)
            errors.append(_reason(t, e))
            continue
        usage = _usage(resp)
        ms = _record(t, purpose, start, usage, i > 0, True, user_id)
        text = _THINK.sub("", resp.choices[0].message.content or "").strip()
        return Completion(text, t.provider, t.model, i > 0, errors[-1] if errors else "", usage, ms)
    raise ModelUnavailable("; ".join(errors) or "no model configured")


async def astream(messages: list[dict], *, purpose: str = "answer", max_tokens: int | None = None,
                  private: bool = False, allow_cloud: bool = False,
                  user_id: str | None = None) -> AsyncIterator[dict]:
    """Yields {"type":"model", provider, model, fallback, fallback_reason} once, then {"type":"delta","text"}
    chunks, then {"type":"usage", prompt_tokens, completion_tokens, total_tokens}."""
    errors: list[str] = []
    for i, t in enumerate(targets(private, allow_cloud, purpose)):
        start, started, usage = time.monotonic(), False, {}
        try:
            resp = await litellm.acompletion(model=t.model, messages=messages, stream=True,
                                             stream_options={"include_usage": True},
                                             **_kwargs(t, False, max_tokens))
            async for part in resp:
                usage = _usage(part) or usage
                text = part.choices[0].delta.content if part.choices else None
                if not text:
                    continue
                if not started:
                    started = True
                    yield {"type": "model", "provider": t.provider, "model": t.model, "fallback": i > 0,
                           "fallback_reason": errors[-1] if errors else ""}
                yield {"type": "delta", "text": text}
        except Exception as e:
            _record(t, purpose, start, usage, i > 0, False, user_id)
            if started:
                raise  # half an answer is already out; never splice a second model's text onto it
            errors.append(_reason(t, e))
            continue
        _record(t, purpose, start, usage, i > 0, True, user_id)
        yield {"type": "usage", **usage}
        return
    raise ModelUnavailable("; ".join(errors) or "no model configured")


async def astructured(messages: list[dict], schema, **kw):
    """Returns an instance of the pydantic model `schema`. Retries once with the validation error if the
    model's JSON does not fit."""
    from pydantic import ValidationError

    sys = {"role": "system", "content": "Reply with only a JSON object matching this JSON schema:\n"
           + json.dumps(schema.model_json_schema())}
    msgs = [sys, *messages]
    for attempt in range(2):
        out = await acomplete(msgs, json_mode=True, **kw)
        try:
            return schema.model_validate_json(_strip_fence(out.text))
        except ValidationError as e:
            if attempt:
                raise
            msgs = [*msgs, {"role": "assistant", "content": out.text},
                    {"role": "user", "content": f"That JSON was invalid: {e}. Reply with corrected JSON only."}]


def _strip_fence(s: str) -> str:
    return re.sub(r"^```(?:json)?\s*|\s*```$", "", s.strip())
