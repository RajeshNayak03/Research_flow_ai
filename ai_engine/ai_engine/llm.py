"""The only place ai_engine reaches an LLM: through the project's llm_gateway package.

Tests and scripts can swap the model with set_llm().
"""
from typing import Callable

# fn(messages, *, purpose, json_mode, private, allow_cloud) -> (text, meta dict)
LLM = Callable[..., tuple[str, dict]]
_llm: LLM | None = None


def set_llm(fn: LLM | None) -> None:
    global _llm
    _llm = fn


def _gateway(messages, *, purpose, json_mode=False, private=False, allow_cloud=False):
    from llm_gateway import complete_with_meta  # top-level package from the gateway thread

    c = complete_with_meta(messages, purpose=purpose, json_mode=json_mode,
                           private=private, allow_cloud=allow_cloud)
    return c.text, {"provider": c.provider, "model": c.model, "fallback": c.fallback,
                    "fallback_reason": c.fallback_reason}


def complete(messages: list[dict], *, purpose: str, json_mode: bool = False,
             private: bool = False, allow_cloud: bool = False) -> tuple[str, dict]:
    """purpose: plan | rewrite | answer | verify. private=True whenever user-uploaded text is in the prompt.
    Inside a research run, each call counts against the run's budget (raises BudgetExceeded when used up)."""
    from .agents import budget

    if (b := budget.current.get()) is not None:
        b.model_call()
    return (_llm or _gateway)(messages, purpose=purpose, json_mode=json_mode,
                              private=private, allow_cloud=allow_cloud)
