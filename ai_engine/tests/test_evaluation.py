import json

from ai_engine.evaluation import run_eval
from ai_engine.evaluation.metrics import faithfulness, mrr, recall_at_k
from ai_engine.retrieval.store import Store

from .conftest import HashEmbedder, OverlapReranker


def test_metrics():
    assert recall_at_k([False, True, True], 2, k=2) == 0.5
    assert mrr([False, False, True]) == 1 / 3
    assert faithfulness([{"verdict": "supported"}, {"verdict": "partial"}, {"verdict": "unsupported"}]) == 0.5


def test_bundled_eval_runs_end_to_end():
    # Mechanics only: the fake embedder's numbers say nothing about real BGE quality.
    store = Store(HashEmbedder(), path=":memory:")
    run_eval.load(store, run_eval.HERE / "corpus", 60)
    dataset = [json.loads(l) for l in (run_eval.HERE / "dataset.jsonl").read_text().splitlines()]
    res = run_eval.evaluate(store, OverlapReranker(), dataset, k=5)
    assert set(res) == {"bm25", "dense", "hybrid", "hybrid+rerank"}
    assert all(0 <= m["recall@k"] <= 1 for m in res.values())
