"""Fail CI if BM25 or hybrid retrieval drops below the measured PR 10 numbers on the bundled eval set.

    python .github/scripts/benchmark_gate.py            # bm25 + hybrid, real BGE-M3 on the CPU
    python .github/scripts/benchmark_gate.py bm25       # bm25 only, no model download

Baselines: ai_engine/ai_engine/evaluation/results/2026-12-11_retrieval_gpu.json (the CPU run matched it exactly).
To raise or lower a baseline, edit BASELINE in the same PR and say why.
"""
import json
import sys

from ai_engine.evaluation import run_eval
from ai_engine.retrieval.store import Store

BASELINE = {"bm25": {"recall@k": 0.955, "mrr": 0.873}, "hybrid": {"recall@k": 0.955, "mrr": 0.939}}
TOLERANCE = 0.005  # summary values are rounded to 3 places; anything larger is a real regression


def main(names: list[str]) -> int:
    if "hybrid" in names:
        from ai_engine.retrieval.models import BGEEmbedder
        embedder = BGEEmbedder()
    else:
        from tests.conftest import HashEmbedder  # BM25 ignores the embedder; this just skips the download
        embedder = HashEmbedder()
    store = Store(embedder, path=":memory:")
    run_eval.load(store, run_eval.HERE / "corpus", 60)  # 60-word chunks, as in the measured run
    dataset = [json.loads(l) for l in (run_eval.HERE / "dataset.jsonl").read_text().splitlines() if l.strip()]
    all_methods = run_eval.methods
    run_eval.methods = lambda *a: {n: f for n, f in all_methods(*a).items() if n in names}  # no reranker needed
    summary, _ = run_eval.evaluate(store, None, dataset, k=5)

    failed = False
    for name in names:
        for metric, floor in BASELINE[name].items():
            got = summary[name][metric]
            ok = got >= floor - TOLERANCE
            failed |= not ok
            print(f"{'ok  ' if ok else 'FAIL'} {name:7} {metric:9} {got:.3f} (baseline {floor:.3f})")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or list(BASELINE)))
