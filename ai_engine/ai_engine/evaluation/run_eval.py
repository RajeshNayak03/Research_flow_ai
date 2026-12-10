"""Compare BM25, dense, hybrid (RRF) and hybrid+rerank on a small labelled set.

    python -m ai_engine.evaluation.run_eval            # retrieval metrics, real BGE models
    python -m ai_engine.evaluation.run_eval --llm      # also answer each question and score faithfulness

The bundled set is 14 questions written by the developer over 4 short notes: a smoke benchmark for
regressions, not a human-validated benchmark. Swap in --corpus/--dataset for a real one.
"""
import argparse
import json
from pathlib import Path

from .. import config
from ..ingestion import chunk_pages, parse
from ..retrieval.fusion import rrf
from ..retrieval.hybrid import hybrid_search
from .metrics import faithfulness, mrr, recall_at_k

HERE = Path(__file__).parent
PROJECT = "eval"


def load(store, corpus: Path, chunk_tokens: int) -> None:
    for f in sorted(corpus.iterdir()):
        store.add(PROJECT, f.name, f.name, chunk_pages(parse(f), chunk_tokens, chunk_tokens // 5))


def rankings(store, reranker, q: str, k: int) -> dict[str, list[dict]]:
    sparse = store.sparse(PROJECT, q, config.CANDIDATES)
    dense = store.dense(PROJECT, q, config.CANDIDATES)
    by_id = {h["id"]: h for h in sparse + dense}
    fused = [by_id[i] for i, _ in rrf([[h["id"] for h in sparse], [h["id"] for h in dense]], config.RRF_K)]
    return {"bm25": sparse[:k], "dense": dense[:k], "hybrid": fused[:k],
            "hybrid+rerank": hybrid_search(store, reranker, PROJECT, [q], k)}


def evaluate(store, reranker, dataset: list[dict], k: int = 5) -> dict:
    chunks = store._project_bm25(PROJECT)[1]
    totals: dict[str, dict[str, float]] = {}
    for item in dataset:
        rel = lambda h: h["doc_id"] == item["doc"] and item["contains"].lower() in h["text"].lower()
        n_rel = sum(rel(c) for c in chunks)
        assert n_rel, f"no chunk contains the answer for: {item['question']}"
        for method, hits in rankings(store, reranker, item["question"], k).items():
            flags = [rel(h) for h in hits]
            t = totals.setdefault(method, {"recall@k": 0.0, "mrr": 0.0})
            t["recall@k"] += recall_at_k(flags, n_rel, k)
            t["mrr"] += mrr(flags)
    return {m: {name: round(v / len(dataset), 3) for name, v in t.items()} for m, t in totals.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=Path, default=HERE / "corpus")
    ap.add_argument("--dataset", type=Path, default=HERE / "dataset.jsonl")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--chunk-tokens", type=int, default=60)  # small notes need small chunks to be a real test
    ap.add_argument("--llm", action="store_true", help="also generate answers and score faithfulness")
    args = ap.parse_args()

    from .. import engine
    from ..retrieval.models import BGEEmbedder, BGEReranker
    from ..retrieval.store import Store

    store, reranker = Store(BGEEmbedder(), path=":memory:"), BGEReranker()
    engine.configure(store, reranker)
    load(store, args.corpus, args.chunk_tokens)
    dataset = [json.loads(l) for l in args.dataset.read_text().splitlines() if l.strip()]
    results = {"k": args.k, "questions": len(dataset), "embed_model": config.EMBED_MODEL,
               "rerank_model": config.RERANK_MODEL, "retrieval": evaluate(store, reranker, dataset, args.k)}
    if args.llm:
        from ..agents.verify import verify_claims
        from ..rag.citations import claims

        scores = []
        for item in dataset:
            r = engine.answer(PROJECT, item["question"], allow_cloud=True)
            ev = {c["evidence_id"]: c for c in r["citations"]}
            scores.append(faithfulness(verify_claims(claims(r["answer"]), ev, True)) if r["answer"] else 0.0)
        results["faithfulness"] = round(sum(scores) / len(scores), 3)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
