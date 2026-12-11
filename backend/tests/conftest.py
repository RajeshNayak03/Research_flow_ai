import json
import re
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import config, db as dbm  # app.config puts the repo root on sys.path first
import ai_engine
from ai_engine import llm as engine_llm
from ai_engine.retrieval.store import Store
from llm_gateway import gateway
import llm_gateway.config as gw_config

ENGINE_TESTS = config.ROOT / "ai_engine" / "tests"


def _engine_fakes():
    import importlib.util
    spec = importlib.util.spec_from_file_location("engine_fakes", ENGINE_TESTS / "conftest.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


fakes = _engine_fakes()


class RecordingLLM(fakes.ScriptedLLM):
    """ai_engine's scripted model, plus the gateway route each call would take."""

    def __call__(self, messages, *, purpose, json_mode=False, private=False, allow_cloud=False):
        text, meta = super().__call__(messages, purpose=purpose, json_mode=json_mode, private=private, allow_cloud=allow_cloud)
        route = gateway.targets(private, allow_cloud, purpose)
        self.calls[-1]["route"] = [t.provider for t in route]
        return text, {**meta, "provider": route[0].provider, "model": route[0].model}


class FakeLitellm:
    """Streams a fixed reply for the gateway's general (no documents) path."""

    def __init__(self):
        self.calls, self.fail = [], set()

    async def acompletion(self, model, messages, **kw):
        self.calls.append({"model": model, "messages": messages})
        if model in self.fail:
            raise ConnectionError("down")

        async def gen():
            for w in "RAG means retrieval augmented generation.".split(" "):
                yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=w + " "))])
        return gen()


@pytest.fixture
def fake(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    from ai_engine import config as engine_config, engine as engine_mod
    monkeypatch.setattr(engine_config, "DATA_DIR", tmp_path)  # research checkpoints go here too
    monkeypatch.setattr(engine_mod, "_saver", None)
    monkeypatch.setattr(gw_config, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gw_config, "CLOUD_RETRIES", 0, raising=False)
    lite = FakeLitellm()
    monkeypatch.setattr(gateway.litellm, "acompletion", lite.acompletion)
    model = RecordingLLM()
    engine_llm.set_llm(model)
    ai_engine.configure(Store(fakes.HashEmbedder(), path=":memory:"), fakes.OverlapReranker())
    dbm.init(f"sqlite:///{tmp_path / 't.db'}")
    yield SimpleNamespace(model=model, lite=lite)
    engine_llm.set_llm(None)
    ai_engine.configure(None, None)


@pytest.fixture
def client(fake):
    from app.main import app
    with TestClient(app) as c:
        yield c


def signup(c, email="a@x.com"):
    r = c.post("/api/v1/auth/register", json={"email": email, "password": "password123", "name": "A"})
    assert r.status_code == 201, r.text
    return r


def make_pdf(pages: list[str]) -> bytes:
    import pymupdf
    doc = pymupdf.open()
    for text in pages:
        doc.new_page().insert_text((72, 72), text)
    return doc.tobytes()


def events(text: str) -> list[tuple[str, dict]]:
    out = []
    for block in text.strip().split("\n\n"):
        lines = dict(l.split(": ", 1) for l in block.splitlines() if not l.startswith(":"))
        if "event" in lines:
            out.append((lines["event"], json.loads(lines["data"])))
    return out
