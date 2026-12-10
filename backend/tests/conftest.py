import hashlib
import math
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import config, db as dbm, ingest, llm


def fake_vec(text: str, dim: int = 64) -> list[float]:
    v = [0.0] * dim
    for w in text.lower().split():
        v[int(hashlib.md5(w.strip(".,?").encode()).hexdigest(), 16) % dim] += 1
    n = math.sqrt(sum(x * x for x in v)) or 1
    return [x / n for x in v]


class FakeLLM:
    """Records which models were called; can be told to fail for a provider."""

    def __init__(self):
        self.calls, self.fail = [], set()
        self.reply = "Transformers use attention [1]. Bogus citation [9]."

    async def acompletion(self, model, messages, **kw):
        self.calls.append({"model": model, "messages": messages})
        if model in self.fail:
            raise ConnectionError("down")

        async def gen():
            for word in self.reply.split(" "):
                yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=word + " "))])
        return gen()

    def embedding(self, model, input, **kw):
        return SimpleNamespace(data=[{"embedding": fake_vec(t)} for t in input])


@pytest.fixture
def fake(monkeypatch, tmp_path):
    f = FakeLLM()
    monkeypatch.setattr(llm.litellm, "acompletion", f.acompletion)
    monkeypatch.setattr(llm.litellm, "embedding", f.embedding)
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "GEMINI_API_KEY", "test-key")
    dbm.init(f"sqlite:///{tmp_path / 't.db'}")
    ingest.init_qdrant(":memory:")
    return f


@pytest.fixture
def client(fake):
    with TestClient(__import__("app.main").main.app) as c:
        yield c


def signup(c, email="a@x.com"):
    r = c.post("/api/v1/auth/register", json={"email": email, "password": "password123", "name": "A"})
    assert r.status_code == 201, r.text
    return r


def make_pdf(pages: list[str]) -> bytes:
    """Minimal valid PDF with one line of text per page."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for text in pages:
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
        objs.append(f"<< /Length {len(stream)} >>\nstream\n{stream.decode()}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {len(objs)} 0 R >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(pages)} >>"
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


def events(text: str) -> list[tuple[str, dict]]:
    import json
    out = []
    for block in text.strip().split("\n\n"):
        lines = dict(l.split(": ", 1) for l in block.splitlines() if not l.startswith(":"))
        if "event" in lines:
            out.append((lines["event"], json.loads(lines["data"])))
    return out
