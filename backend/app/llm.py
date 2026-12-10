"""Model gateway (D-30, D-32). Every LLM and embedding call goes through here via LiteLLM.

Routing rule: prompts that contain uploaded document text go to the local model unless the
project allows cloud. Fallback (cloud -> local) never sends private text to the cloud.
"""
import time
from dataclasses import dataclass

import litellm

from . import config
from .db import SessionLocal, Usage


@dataclass
class Target:
    provider: str  # cloud | local
    model: str


def targets(private: bool, allow_cloud: bool) -> list[Target]:
    local = Target("local", config.LOCAL_MODEL)
    if config.GEMINI_API_KEY and (not private or allow_cloud):
        return [Target("cloud", config.CLOUD_MODEL), local]
    return [local]


def _kwargs(t: Target) -> dict:
    return {"api_key": config.GEMINI_API_KEY} if t.provider == "cloud" else {"api_base": config.OLLAMA_BASE}


def _log(user_id: str, kind: str, t: Target, start: float, tokens: int, fallback: bool, ok: bool) -> None:
    with SessionLocal() as db:
        db.add(Usage(user_id=user_id, kind=kind, provider=t.provider, model=t.model, approx_tokens=tokens,
                     latency_ms=int((time.monotonic() - start) * 1000), fallback=fallback, ok=ok))
        db.commit()


class ModelUnavailable(Exception):
    pass


async def stream_chat(user_id: str, messages: list[dict], private: bool, allow_cloud: bool):
    """Yields {"type": "model", ...} once, then {"type": "delta", "text": ...} chunks."""
    plan = targets(private, allow_cloud)
    errors = []
    for i, t in enumerate(plan):
        start, out, started = time.monotonic(), [], False
        try:
            resp = await litellm.acompletion(model=t.model, messages=messages, stream=True, timeout=120, **_kwargs(t))
            async for part in resp:
                text = part.choices[0].delta.content or ""
                if not text:
                    continue
                if not started:
                    started = True
                    yield {"type": "model", "provider": t.provider, "model": t.model, "fallback": i > 0,
                           "fallback_reason": errors[-1] if errors else ""}
                out.append(text)
                yield {"type": "delta", "text": text}
            # shortcut: tokens estimated as chars/4, read real usage from providers when the Usage page needs exact numbers
            _log(user_id, "chat", t, start, sum(map(len, out)) // 4, i > 0, True)
            return
        except Exception as e:  # provider errors vary (429, timeout, connection refused); all mean "try next"
            _log(user_id, "chat", t, start, 0, i > 0, False)
            if started:
                raise  # half an answer was already streamed; don't splice a second model's text onto it
            errors.append(_reason(t, e))
    raise ModelUnavailable("; ".join(errors))


def _reason(t: Target, e: Exception) -> str:
    if t.provider == "cloud":
        if isinstance(e, litellm.RateLimitError):
            return "Gemini free limit reached"
        return "Gemini unavailable"
    return "Local model not reachable (is Ollama running and the model pulled?)"


def embed(user_id: str, texts: list[str]) -> list[list[float]]:
    """Always local (bge-m3 via Ollama), so document text is never sent out just to be indexed."""
    t, start, vecs = Target("local", config.EMBED_MODEL), time.monotonic(), []
    for i in range(0, len(texts), 16):
        r = litellm.embedding(model=t.model, input=texts[i:i + 16], api_base=config.OLLAMA_BASE)
        vecs += [d["embedding"] for d in r.data]
    _log(user_id, "embed", t, start, sum(map(len, texts)) // 4, False, True)
    return vecs
