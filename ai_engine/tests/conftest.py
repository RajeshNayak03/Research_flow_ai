"""Fakes so the whole pipeline runs without GPU, model downloads or an API key."""
import hashlib
import json
import math
import re

import pytest

from ai_engine import engine, llm
from ai_engine.retrieval.store import Store, tokenize


class HashEmbedder:
    """Bag-of-words hashed into 256 dims: similar wording -> similar vectors."""
    name = "test-hash"
    dim = 256

    def embed(self, texts):
        out = []
        for t in texts:
            v = [0.0] * self.dim
            for tok in tokenize(t):
                v[int(hashlib.md5(tok.encode()).hexdigest(), 16) % self.dim] += 1
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / n for x in v])
        return out


class OverlapReranker:
    def score(self, query, passages):
        q = set(tokenize(query))
        return [len(q & set(tokenize(p))) - 1.0 for p in passages]


class ScriptedLLM:
    """Answers by citing the first evidence id it sees; records every call."""

    def __init__(self):
        self.calls = []
        self.answer_text = None  # override to test bad model output
        self.verdict = "supported"
        self.contradictions = []  # what the contradiction finder returns
        self.relation = "supports"  # fact-check label for every passage
        self.extraction = {}  # paper extraction reply
        self.review = {}  # literature review replies by prompt: "themes", "gaps", "screen"
        self.graph = {}  # knowledge-graph extraction reply
        self.standalone = None  # follow-up rewrite reply; None = no usable answer
        self.route = None  # routing reply: {"mode": ..., "reason": ...}; None = no usable answer

    def __call__(self, messages, *, purpose, json_mode=False, private=False, allow_cloud=False):
        self.calls.append({"purpose": purpose, "private": private, "allow_cloud": allow_cloud})
        meta = {"provider": "fake", "model": "fake-1", "fallback": False, "fallback_reason": None}
        prompt = messages[-1]["content"]
        if purpose == "plan" and '"mode"' in prompt:
            return json.dumps(self.route) if self.route else "not json", meta
        if purpose == "plan":
            return json.dumps({"subquestions": ["sub question one"]}), meta
        if purpose == "rewrite" and "standalone question" in prompt:
            self.calls[-1]["prompt"] = prompt
            return (json.dumps({"question": self.standalone}) if self.standalone else "not json"), meta
        if purpose == "rewrite":
            return json.dumps({"queries": ["alternate phrasing"]}), meta
        if purpose == "verify" and '"contradictions"' in prompt:
            return json.dumps({"contradictions": self.contradictions}), meta
        if purpose == "verify" and '"labels"' in prompt:  # fact check: every passage gets self.relation
            ids = dict.fromkeys(re.findall(r"^\[(E\d+)\]", prompt, re.M))
            return json.dumps({"labels": [{"evidence_id": i, "relation": self.relation, "rationale": "r"}
                                          for i in ids]}), meta
        if purpose == "verify" and '"group": 1' in prompt:  # theme names
            return json.dumps(self.review.get("themes", {})), meta
        if purpose == "verify" and '"gaps"' in prompt:
            return json.dumps(self.review.get("gaps", {})), meta
        if purpose == "verify" and '"decision"' in prompt:  # screening
            return json.dumps(self.review.get("screen", {})), meta
        if purpose == "verify" and '"relations"' in prompt:
            return json.dumps(self.graph), meta
        if purpose == "verify" and '"sample_size"' in prompt:  # paper extraction
            return json.dumps(self.extraction), meta
        if purpose == "verify":
            n = len(re.findall(r"^Claim \d+:", prompt, re.M))
            return json.dumps({"verdicts": [{"claim": i, "verdict": self.verdict, "reason": "x"}
                                            for i in range(1, n + 1)]}), meta
        if '"cells"' in prompt:  # comparison table: one cell per item citing the first passage
            first = re.search(r"^\[(E\d+)\]", prompt, re.M).group(1)
            return json.dumps({"items": ["A", "B"], "dimensions": ["speed"], "cells": [
                {"item": "A", "dimension": "speed", "text": f"A is fast [{first}]."},
                {"item": "B", "dimension": "speed", "text": "B is slow [E99]."}]}), meta  # E99: invented, must go
        if self.answer_text is not None:
            return self.answer_text, meta
        first = re.search(r"\[(E\d+)\]", prompt)
        return (f"The finding is described in the source [{first.group(1)}]." if first
                else "INSUFFICIENT_EVIDENCE"), meta


@pytest.fixture
def fake_llm():
    f = ScriptedLLM()
    llm.set_llm(f)
    yield f
    llm.set_llm(None)


@pytest.fixture
def eng(fake_llm):
    store = Store(HashEmbedder(), path=":memory:")
    engine.configure(store, OverlapReranker())
    yield engine
    engine.configure(None, None)


@pytest.fixture
def pdf(tmp_path):
    import pymupdf as fitz

    path = tmp_path / "paper.pdf"
    doc = fitz.open()
    for text in ["Introduction. Photosynthesis converts light into chemical energy in plants.",
                 "Results. The enzyme rubisco fixes carbon dioxide during the Calvin cycle.",
                 "Discussion. Coral reefs bleach when ocean temperature rises."]:
        doc.new_page().insert_text((72, 72), text)
    doc.save(path)
    return path
