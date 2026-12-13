"""Where background work runs (workflow §14: durable queue). Default: a thread in the API process (D-35).
RF_QUEUE=celery sends each job to a Celery worker through Redis instead (`celery -A app.worker worker`), so long
research runs survive an API restart and can run on another machine. Job arguments must be JSON values."""
import threading
from typing import Callable

from . import config

JOBS: dict[str, Callable] = {}  # name -> function; only these can be run by a worker


def job(fn: Callable) -> Callable:
    JOBS[fn.__name__] = fn
    return fn


_app = None


def celery_app():
    """shortcut: one queue, default retry policy; add routing per job type if research and ingestion compete."""
    global _app
    if _app is None:
        from celery import Celery
        _app = Celery("researchflow", broker=config.REDIS_URL, backend=None)
        _app.conf.update(task_acks_late=True, worker_prefetch_multiplier=1, task_serializer="json", accept_content=["json"])
    return _app


def submit(fn: Callable, *args) -> None:
    if fn.__name__ not in JOBS:
        raise ValueError(f"{fn.__name__} is not a registered job")
    if config.QUEUE == "celery":
        celery_app().send_task("researchflow.run", args=[fn.__name__, list(args)])
    else:
        threading.Thread(target=fn, args=args, daemon=True).start()


def run(name: str, args: list) -> None:
    """Worker side: run a registered job by name (never an arbitrary import path)."""
    JOBS[name](*args)
