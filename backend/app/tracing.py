"""Optional Langfuse tracing of model calls (workflow §17: track model versions, tokens, latency, errors), on when
LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY are set. Privacy (§17: no confidential content to external tracing
without consent): only metadata is sent, never prompts, documents or answers. Sent in batches from one thread, so a
slow or failing Langfuse never slows an answer; events are dropped when the buffer is full."""
import logging
import queue
import threading
import uuid
from datetime import datetime, timezone

import httpx

from . import config

log = logging.getLogger("researchflow.tracing")
_q: queue.Queue = queue.Queue(maxsize=1000)
_started = False


def enabled() -> bool:
    return all(config.LANGFUSE_KEYS)


def event(r: dict) -> dict:
    """One gateway usage record -> a Langfuse ingestion event (generation-create), metadata only."""
    ts = datetime.now(timezone.utc).isoformat()
    usage = {k: r[k] for k in ("prompt_tokens", "completion_tokens", "total_tokens") if r.get(k)}
    return {"id": str(uuid.uuid4()), "timestamp": ts, "type": "generation-create",
            "body": {"id": str(uuid.uuid4()), "name": r.get("purpose") or r.get("kind", "chat"), "model": r.get("model"),
                     "startTime": ts, "level": "DEFAULT" if r.get("ok", True) else "ERROR",
                     "usage": {"input": usage.get("prompt_tokens"), "output": usage.get("completion_tokens"),
                               "total": usage.get("total_tokens"), "unit": "TOKENS"} if usage else None,
                     "metadata": {"provider": r.get("provider"), "latency_ms": r.get("latency_ms"),
                                  "fallback": r.get("fallback", False), "user_id": r.get("user_id")}}}


def record(r: dict) -> None:
    global _started
    if not enabled():
        return
    if not _started:
        _started = True
        threading.Thread(target=_sender, daemon=True).start()
    try:
        _q.put_nowait(event(r))
    except queue.Full:
        pass


def _sender() -> None:
    while True:
        batch = [_q.get()]
        while len(batch) < 50 and not _q.empty():
            batch.append(_q.get_nowait())
        try:
            httpx.post(f"{config.LANGFUSE_HOST.rstrip('/')}/api/public/ingestion", json={"batch": batch},
                       auth=config.LANGFUSE_KEYS, timeout=10)
        except httpx.HTTPError as e:
            log.warning("Langfuse send failed (%d events dropped): %s", len(batch), e)
