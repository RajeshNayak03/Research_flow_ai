"""Offline tests: litellm.acompletion is replaced by a fake, so no key, network or Ollama is needed."""
import asyncio
from types import SimpleNamespace as NS

import litellm
import pytest
from pydantic import BaseModel

import llm_gateway
from llm_gateway import config, gateway


def resp(text, usage=(10, 5)):
    return NS(choices=[NS(message=NS(content=text))],
              usage=NS(prompt_tokens=usage[0], completion_tokens=usage[1], total_tokens=sum(usage)))


@pytest.fixture
def calls(monkeypatch):
    """Records each model called. Set calls.behaviour[model] to a text, an exception, or a list of texts."""
    class Log(list):
        behaviour: dict = {}

    log = Log()
    log.behaviour = {}

    async def fake(model, messages, stream=False, **kw):
        log.append((model, kw))
        b = log.behaviour.get(model, "ok")
        if isinstance(b, Exception):
            raise b
        if stream:
            async def gen():
                for chunk in b:
                    yield NS(choices=[NS(delta=NS(content=chunk))], usage=None)
                yield NS(choices=[], usage=NS(prompt_tokens=3, completion_tokens=2, total_tokens=5))
            return gen()
        return resp(b.pop(0) if isinstance(b, list) else b)

    monkeypatch.setattr(litellm, "acompletion", fake)
    monkeypatch.setattr(config, "GEMINI_API_KEY", "test-key")
    return log


def rate_limited():
    return litellm.RateLimitError("quota", llm_provider="gemini", model="x")


def test_public_goes_to_gemini_with_light_model_for_plan(calls):
    out = llm_gateway.complete_with_meta([{"role": "user", "content": "hi"}], purpose="plan")
    assert (out.provider, out.model, out.fallback) == ("cloud", config.CLOUD_LIGHT_MODEL, False)
    assert out.usage["total_tokens"] == 15
    assert calls[0][1]["num_retries"] == config.CLOUD_RETRIES


def test_private_never_reaches_cloud(calls):
    calls.behaviour[config.LOCAL_MODEL] = ConnectionError("ollama down")
    with pytest.raises(llm_gateway.ModelUnavailable):
        llm_gateway.complete([{"role": "user", "content": "secret"}], private=True)
    assert [m for m, _ in calls] == [config.LOCAL_MODEL]


def test_private_with_project_opt_in_uses_cloud(calls):
    assert llm_gateway.complete_with_meta([], private=True, allow_cloud=True).provider == "cloud"


def test_quota_falls_back_to_qwen_and_strips_think(calls):
    calls.behaviour[config.CLOUD_MODEL] = rate_limited()
    calls.behaviour[config.LOCAL_MODEL] = "<think>hmm</think>\nanswer"
    out = llm_gateway.complete_with_meta([], purpose="answer")
    assert (out.provider, out.text, out.fallback_reason) == ("local", "answer", "Gemini free limit reached")


def test_no_key_means_local_only(calls, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
    assert gateway.targets() == [gateway.Target("local", config.LOCAL_MODEL)]


def test_usage_sink_gets_one_row_per_attempt(calls):
    rows = []
    llm_gateway.set_usage_sink(rows.append)
    try:
        calls.behaviour[config.CLOUD_MODEL] = rate_limited()
        llm_gateway.complete([], user_id="u1")
    finally:
        llm_gateway.set_usage_sink(None)
    assert [(r["provider"], r["ok"], r["fallback"]) for r in rows] == [("cloud", False, False), ("local", True, True)]
    assert rows[1]["user_id"] == "u1" and rows[1]["total_tokens"] == 15


def test_stream_events_and_fallback_before_first_token(calls):
    calls.behaviour[config.CLOUD_MODEL] = rate_limited()
    calls.behaviour[config.LOCAL_MODEL] = ["Hel", "lo"]

    async def go():
        return [e async for e in llm_gateway.astream([])]

    ev = asyncio.run(go())
    assert ev[0]["type"] == "model" and ev[0]["provider"] == "local" and ev[0]["fallback"]
    assert "".join(e["text"] for e in ev if e["type"] == "delta") == "Hello"
    assert ev[-1] == {"type": "usage", "prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 5}


class Plan(BaseModel):
    steps: list[str]


def test_structured_retries_once_on_bad_json(calls):
    calls.behaviour[config.CLOUD_MODEL] = ['{"steps": "nope"}', '```json\n{"steps": ["a", "b"]}\n```']
    assert llm_gateway.structured([], Plan).steps == ["a", "b"]
    assert calls[0][1]["response_format"] == {"type": "json_object"}


def test_json_replies_are_length_capped():
    from llm_gateway import config, gateway
    local = gateway.Target("local", config.LOCAL_MODEL)
    assert gateway._kwargs(local, True, None)["max_tokens"] == config.JSON_MAX_TOKENS
    assert gateway._kwargs(local, True, 300)["max_tokens"] == 300
    assert "max_tokens" not in gateway._kwargs(local, False, None)  # free-text answers keep their full length


def test_redact_masks_personal_identifiers_but_not_research_numbers():
    from llm_gateway.gateway import redact
    assert redact("Contact jane.doe@uni.edu or +91 98765 43210.") == "Contact [EMAIL] or [PHONE]."
    assert redact("Card 4111 1111 1111 1111 ok, call (555) 123-4567") == "Card [CARD] ok, call [PHONE]"
    assert redact("SSN 123-45-6789, Aadhaar 1234 5678 9012, PAN ABCDE1234F") == "SSN [ID], Aadhaar [ID], PAN [ID]"
    kept = ("In 2021, n=120 (p < 0.05), 91.5% accuracy, pages 12-15, 1,234,567 cases, 2019-2021, 2020-01-15, "
            "DOI 10.1016/S0140-6736(97)11096-0, ISBN 978-3-16-148410-0")
    assert redact(kept) == kept


def test_private_prompts_are_redacted_only_on_the_way_to_the_cloud(monkeypatch):
    import asyncio
    from types import SimpleNamespace as NS
    from llm_gateway import config, gateway
    sent = []

    async def fake(model, messages, **kw):
        sent.append((model, messages[0]["content"]))
        if model == config.CLOUD_MODEL:
            raise ConnectionError("down")
        return NS(choices=[NS(message=NS(content="ok"))], usage=None)
    monkeypatch.setattr(config, "GEMINI_API_KEY", "k")
    monkeypatch.setattr(gateway.litellm, "acompletion", fake)
    msg = [{"role": "user", "content": "Email jane@x.org"}]
    asyncio.run(gateway.acomplete(msg, private=True, allow_cloud=True))
    assert sent == [(config.CLOUD_MODEL, "Email [EMAIL]"), (config.LOCAL_MODEL, "Email jane@x.org")]
    sent.clear()
    asyncio.run(gateway.acomplete(msg, private=False))  # the question alone: not document text, sent as written
    assert sent[0] == (config.CLOUD_MODEL, "Email jane@x.org")
