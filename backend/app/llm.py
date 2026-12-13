"""Backend side of the model gateway (D-30, D-32). Routing, fallback and privacy live in llm_gateway/."""
import llm_gateway
from llm_gateway import ModelUnavailable  # noqa: F401  (re-exported for main.py)

from . import tracing
from .db import SessionLocal, Usage


def _sink(r: dict) -> None:
    tracing.record(r)
    with SessionLocal() as db:
        db.add(Usage(user_id=r.get("user_id"), kind=r.get("purpose") or r.get("kind", "chat"), provider=r["provider"],
                     model=r["model"], approx_tokens=r.get("total_tokens") or 0, latency_ms=r.get("latency_ms", 0),
                     fallback=r.get("fallback", False), ok=r.get("ok", True)))
        db.commit()


def install_usage_sink() -> None:
    llm_gateway.set_usage_sink(_sink)


async def stream_chat(user_id: str, messages: list[dict], private: bool, allow_cloud: bool):
    """Yields {"type":"model",...} once, then {"type":"delta","text"}; raises ModelUnavailable."""
    async for ev in llm_gateway.astream(messages, private=private, allow_cloud=allow_cloud, user_id=user_id):
        if ev["type"] != "usage":
            yield ev
