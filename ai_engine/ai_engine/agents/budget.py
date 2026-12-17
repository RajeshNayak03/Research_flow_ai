"""Per-run budgets (workflow §8: "Prevent unbounded loops through explicit time, token, tool-call and monetary budgets").

The run's Budget lives in a ContextVar, so llm.complete counts every model call of the run, including calls made in
LangGraph's worker threads (LangGraph copies the context into them). Money is not tracked: local Qwen is free and
Gemini's free tier has a daily request cap, which the model-call limit already bounds.
"""
import threading
import time
from contextvars import ContextVar
from dataclasses import dataclass, field

from .. import config


class BudgetExceeded(BaseException):
    """A run used up its budget. The engine turns this into a partial report from the last checkpoint.
    BaseException, so the `except Exception` fallbacks around model calls (planner, verifier) don't swallow it."""


@dataclass
class Budget:
    max_seconds: float = config.RUN_MAX_SECONDS
    max_model_calls: int = config.RUN_MAX_MODEL_CALLS
    max_search_calls: int = config.RUN_MAX_SEARCH_CALLS
    started: float = field(default_factory=time.monotonic)
    model_calls: int = 0
    search_calls: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def check(self) -> None:
        if time.monotonic() - self.started > self.max_seconds:
            raise BudgetExceeded(f"the time limit of {round(self.max_seconds / 60)} minutes was reached")

    def model_call(self) -> None:
        with self._lock:
            if self.model_calls >= self.max_model_calls:
                raise BudgetExceeded(f"the limit of {self.max_model_calls} model calls was reached")
            self.model_calls += 1
        self.check()

    def search_call(self) -> None:
        with self._lock:
            if self.search_calls >= self.max_search_calls:
                raise BudgetExceeded(f"the limit of {self.max_search_calls} paper/web searches was reached")
            self.search_calls += 1
        self.check()

    def usage(self) -> dict:
        return {"seconds": round(time.monotonic() - self.started, 1), "model_calls": self.model_calls,
                "search_calls": self.search_calls, "max_seconds": self.max_seconds,
                "max_model_calls": self.max_model_calls, "max_search_calls": self.max_search_calls}


current: ContextVar[Budget | None] = ContextVar("rf_budget", default=None)
