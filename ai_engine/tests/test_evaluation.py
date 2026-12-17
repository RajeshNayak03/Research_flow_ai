import json
import math

from ai_engine.evaluation import run_eval
from ai_engine.evaluation.metrics import faithfulness, mrr, ndcg_at_k, precision_at_k, recall_at_k
from ai_engine.retrieval.store import Store

from .conftest import HashEmbedder, OverlapReranker


def test_metrics():
    assert recall_at_k([False, True, True], 2, k=2) == 0.5
    assert mrr([False, False, True]) == 1 / 3
    assert faithfulness([{"verdict": "supported"}, {"verdict": "partial"}, {"verdict": "unsupported"}]) == 0.5
    assert precision_at_k([True, False, True, False], 4) == 0.5
    assert ndcg_at_k([True, False], 1, 2) == 1.0 and ndcg_at_k([], 1, 5) == 0.0
    assert abs(ndcg_at_k([False, True], 1, 2) - 1 / math.log2(3)) < 1e-9
    assert ndcg_at_k([True, True, False], 3, 3) < 1.0  # a third relevant passage was missed


def _setup():
    store = Store(HashEmbedder(), path=":memory:")
    run_eval.load(store, run_eval.HERE / "corpus", 60)
    return store, [json.loads(l) for l in (run_eval.HERE / "dataset.jsonl").read_text().splitlines()]


def test_bundled_eval_runs_end_to_end():
    # Mechanics only: the fake embedder's numbers say nothing about real BGE quality.
    # Also asserts every one of the questions has a chunk containing its answer.
    store, dataset = _setup()
    assert len(dataset) >= 50
    res, rows = run_eval.evaluate(store, OverlapReranker(), dataset, k=5)
    assert set(res) == {"bm25", "dense", "hybrid", "hybrid+rerank"}
    assert len(rows) == 4 * len(dataset)
    assert all(0 <= m["recall@k"] <= 1 and m["latency_ms_p50"] >= 0 for m in res.values())


def test_eval_with_llm_scores_faithfulness(fake_llm):
    store, dataset = _setup()
    res, _ = run_eval.evaluate(store, OverlapReranker(), dataset[:3], k=5, llm=True)
    m = res["hybrid"]
    assert m["faithfulness"] == 1.0 and m["scored_rate"] == 1.0 and m["models"] == {"fake-1": 3}


def test_eval_counts_model_outage_instead_of_crashing(fake_llm):
    def down(*a, **k):
        raise RuntimeError("Gemini free limit reached; local model failed")
    from ai_engine import llm
    llm.set_llm(down)
    store, dataset = _setup()
    res, _ = run_eval.evaluate(store, OverlapReranker(), dataset[:2], k=5, llm=True)
    assert res["bm25"]["statuses"] == {"error": 2} and res["bm25"]["scored_rate"] == 0.0


def _benchmark():
    return [json.loads(l) for l in (run_eval.HERE / "benchmark.jsonl").read_text().splitlines()]


def test_benchmark_is_bigger_and_keeps_the_gated_set_first():
    bench, (_, gated) = _benchmark(), _setup()
    assert len(bench) >= 150 and bench[:len(gated)] == gated  # the CI baselines stay comparable
    none = [b for b in bench if b.get("answerable") is False]
    assert len(none) >= 20 and all("doc" not in b for b in none)
    assert len({b["question"] for b in bench}) == len(bench)


def test_no_answer_questions_score_abstention_not_recall(fake_llm):
    store, _ = _setup()
    bench = _benchmark()
    sample = bench[:2] + [b for b in bench if b.get("answerable") is False][:2]
    res, rows = run_eval.evaluate(store, OverlapReranker(), sample, k=5, llm=True)
    m = res["hybrid+rerank"]
    assert m["no_answer_questions"] == 2 and 0 <= m["ndcg@k"] <= 1 and 0 < m["precision@k"] <= 1
    assert "recall@k" not in next(r for r in rows if not r["answerable"])
    assert {"no_answer_filtered", "answerable_filtered"} <= set(m) and "no_answer_filtered" not in res["bm25"]
    # The scripted model always answers: right on the 2 answerable questions, wrong on the 2 without an answer.
    assert m["abstention_accuracy"] == 0.5 and m["no_answer_abstained"] == 0.0
    fake_llm.answer_text = "INSUFFICIENT_EVIDENCE"
    res, _ = run_eval.evaluate(store, OverlapReranker(), sample, k=5, llm=True)
    assert res["hybrid"]["no_answer_abstained"] == 1.0 and res["hybrid"]["abstention_accuracy"] == 0.5


SCIFACT_CORPUS = [
    {"doc_id": 1, "title": "Aspirin and stroke", "abstract": ["Daily aspirin lowered the rate of ischemic stroke in adults.", "The effect was small."]},
    {"doc_id": 2, "title": "Vitamin D trial", "abstract": ["Vitamin D supplements did not reduce fractures in older women."]},
    {"doc_id": 3, "title": "Unrelated", "abstract": ["Soil bacteria fix nitrogen in legume roots."]},
    {"doc_id": 4, "title": "Also unrelated", "abstract": ["Comets carry water ice through the solar system."]},
]
SCIFACT_CLAIMS = [
    {"id": 1, "claim": "Aspirin lowers ischemic stroke rate.", "evidence": {"1": [{"sentences": [0], "label": "SUPPORT"}]}, "cited_doc_ids": [1]},
    {"id": 2, "claim": "Vitamin D supplements reduce fractures.", "evidence": {"2": [{"sentences": [0], "label": "CONTRADICT"}]}, "cited_doc_ids": [2]},
    {"id": 3, "claim": "Coffee prevents migraine.", "evidence": {}, "cited_doc_ids": [3]},
]


def test_scifact_scores_documents_and_fact_check_labels(fake_llm):
    from ai_engine.evaluation import scifact

    assert [scifact.gold_label(c) for c in SCIFACT_CLAIMS] == ["supported", "contradicted", "insufficient"]
    assert {d["doc_id"] for d in scifact.subset(SCIFACT_CORPUS, SCIFACT_CLAIMS[:1], docs=2)} >= {1}
    assert len(scifact.subset(SCIFACT_CORPUS, SCIFACT_CLAIMS[:1], docs=2)) == 2
    store = Store(HashEmbedder(), path=":memory:")
    scifact.load(store, SCIFACT_CORPUS, 400)
    fake_llm.relation = "supports"
    res, rows = scifact.evaluate(store, OverlapReranker(), SCIFACT_CLAIMS, k=2, llm=True)
    m = res["bm25"]
    assert m["recall@k"] == 1.0 and m["mrr"] == 1.0  # both claims with evidence find their abstract first
    assert sum("recall@k" in r for r in rows) == 2 * 4  # the NEI claim is not scored for retrieval
    # The fake model says "supports" for every passage. BM25 finds nothing for the NEI claim, so it is
    # (rightly) insufficient there; dense retrieval always returns passages, which the fake then "supports".
    assert m["judged"] == 3 and m["label_accuracy"] == 0.667 and m["confusion"]["insufficient->insufficient"] == 1
    assert res["dense"]["label_accuracy"] == 0.333 and res["dense"]["confusion"]["contradicted->supported"] == 1


def _fake_gateway(monkeypatch, route, base="http://127.0.0.1:9"):
    import types
    gw = types.ModuleType("llm_gateway")
    gw.targets = lambda **kw: [types.SimpleNamespace(provider=p, model=m) for p, m in route]
    gw.config = types.SimpleNamespace(OLLAMA_BASE=base)
    monkeypatch.setitem(__import__("sys").modules, "llm_gateway", gw)


def _exit_message(fn):
    import pytest
    with pytest.raises(SystemExit) as e:
        fn()
    return str(e.value)


def test_check_llm_hint_matches_the_import_failure(monkeypatch):
    import builtins
    real = builtins.__import__

    def fake(missing):
        def imp(name, *a, **kw):
            if name == "llm_gateway":
                raise ModuleNotFoundError(f"No module named {missing!r}", name=missing)
            return real(name, *a, **kw)
        return imp

    monkeypatch.setattr(builtins, "__import__", fake("llm_gateway"))
    assert "PYTHONPATH" in _exit_message(run_eval.check_llm)
    monkeypatch.setattr(builtins, "__import__", fake("litellm"))
    msg = _exit_message(run_eval.check_llm)
    assert "'litellm' is missing" in msg and "PYTHONPATH" not in msg


def test_check_llm_fails_fast_when_ollama_is_down_or_missing_the_model(monkeypatch, capsys):
    import io
    _fake_gateway(monkeypatch, [("local", "ollama_chat/qwen3:8b")])  # nothing listens on port 9
    assert "not reachable" in _exit_message(run_eval.check_llm)

    tags = lambda *a, **kw: io.BytesIO(b'{"models": [{"name": "llama3:latest"}]}')
    monkeypatch.setattr(run_eval.urllib.request, "urlopen", tags)
    assert "ollama pull qwen3:8b" in _exit_message(run_eval.check_llm)

    _fake_gateway(monkeypatch, [("local", "ollama_chat/llama3")])
    run_eval.check_llm()  # "llama3" means llama3:latest, which is pulled

    _fake_gateway(monkeypatch, [("cloud", "gemini/x"), ("local", "ollama_chat/qwen3:8b")])
    run_eval.check_llm()  # Gemini can still answer, so only warn
    assert "warning" in capsys.readouterr().err
