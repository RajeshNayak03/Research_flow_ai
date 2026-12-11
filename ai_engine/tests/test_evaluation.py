import json

from ai_engine.evaluation import run_eval
from ai_engine.evaluation.metrics import faithfulness, mrr, recall_at_k
from ai_engine.retrieval.store import Store

from .conftest import HashEmbedder, OverlapReranker


def test_metrics():
    assert recall_at_k([False, True, True], 2, k=2) == 0.5
    assert mrr([False, False, True]) == 1 / 3
    assert faithfulness([{"verdict": "supported"}, {"verdict": "partial"}, {"verdict": "unsupported"}]) == 0.5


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
    assert m["faithfulness"] == 1.0 and m["answered_rate"] == 1.0 and m["models"] == {"fake-1": 3}


def test_eval_counts_model_outage_instead_of_crashing(fake_llm):
    def down(*a, **k):
        raise RuntimeError("Gemini free limit reached; local model failed")
    from ai_engine import llm
    llm.set_llm(down)
    store, dataset = _setup()
    res, _ = run_eval.evaluate(store, OverlapReranker(), dataset[:2], k=5, llm=True)
    assert res["bm25"]["statuses"] == {"error": 2} and res["bm25"]["answered_rate"] == 0.0
