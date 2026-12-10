"""ResearchFlow model gateway. See docs/LLM_GATEWAY.md for the interface."""
import asyncio

from .gateway import (Completion, ModelUnavailable, acomplete, astream, astructured, set_usage_sink, targets)


def _run(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    raise RuntimeError("Sync call inside a running event loop: use the async version (acomplete/astructured)")


def complete_with_meta(messages: list[dict], **kw) -> Completion:
    return _run(acomplete(messages, **kw))


def complete(messages: list[dict], *, purpose: str = "general", json_mode: bool = False,
             max_tokens: int | None = None, private: bool = False, allow_cloud: bool = False,
             user_id: str | None = None) -> str:
    return complete_with_meta(messages, purpose=purpose, json_mode=json_mode, max_tokens=max_tokens,
                              private=private, allow_cloud=allow_cloud, user_id=user_id).text


def structured(messages: list[dict], schema, **kw):
    return _run(astructured(messages, schema, **kw))


__all__ = ["complete", "complete_with_meta", "structured", "acomplete", "astream", "astructured",
           "set_usage_sink", "targets", "Completion", "ModelUnavailable"]
