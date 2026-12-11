"""Compare BM25, dense, hybrid (RRF) and hybrid+rerank on a labelled set.

    python -m ai_engine.evaluation.run_eval                       # retrieval metrics + latency, real BGE models
    python -m ai_engine.evaluation.run_eval --llm --out res.json  # also answer with each method and score faithfulness

The bundled set is 66 questions written by the developer over 14 short notes: a regression
benchmark, not a human-validated one (the same person wrote the notes and the questions).
Swap in --corpus/--dataset for a real one.
"""
import argparse
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

from .. import config
from ..ingestion import chunk_pages, parse
from ..retrieval.hybrid import hybrid_search
from .metrics import faithfulness, mrr, recall_at_k

HERE = Path(__file__).parent
PROJECT = "eval"


def load(store, corpus: Path, chunk_tokens: int) -> None:
    for f in sorted(corpus.iterdir()):
        store.add(PROJECT, f.name, f.name, chunk_pages(parse(f), chunk_tokens, chunk_tokens // 5))


def methods(store, reranker, k: int) -> dict:
    """Each method as question -> top-k passages, called separately so its latency is its own."""
    return {"bm25": lambda q: store.sparse(PROJECT, q, k),
            "dense": lambda q: store.dense(PROJECT, q, k),
            "hybrid": lambda q: hybrid_search(store, reranker, PROJECT, [q], k, rerank=False),
            "hybrid+rerank": lambda q: hybrid_search(store, reranker, PROJECT, [q], k)}


def _answer(question: str, hits: list[dict]) -> dict:
    from ..agents.verify import verify_claims
    from ..rag.answer import generate, relevant
    from ..rag.citations import claims, label

    try:
        r = generate(question, label(relevant(hits)), allow_cloud=True)
    except Exception as e:  # one model outage must not abort a long run; it is counted, not scored
        return {"status": "error", "faithfulness": None, "model": None, "error": str(e)[:300]}
    model = (r["model"] or {}).get("model")
    if not r["answer"]:
        return {"status": r["status"], "faithfulness": None, "model": model}
    verdicts = verify_claims(claims(r["answer"]), {c["evidence_id"]: c for c in r["citations"]}, True)
    if any(v["verdict"] == "unverified" for v in verdicts):  # judge failed: unknown, not unfaithful
        return {"status": "unverified", "faithfulness": None, "model": model}
    return {"status": r["status"], "faithfulness": faithfulness(verdicts), "model": model}


def evaluate(store, reranker, dataset: list[dict], k: int = 5, llm: bool = False) -> tuple[dict, list]:
    chunks = store._project_bm25(PROJECT)[1]
    fns = methods(store, reranker, k)
    for fn in fns.values():
        fn("warm up")  # model loading and the BM25 build are not query latency
    rows = []
    for item in dataset:
        rel = lambda h: h["doc_id"] == item["doc"] and item["contains"].lower() in h["text"].lower()
        n_rel = sum(rel(c) for c in chunks)
        assert n_rel, f"no chunk contains the answer for: {item['question']}"
        for name, fn in fns.items():
            t0 = time.perf_counter()
            hits = fn(item["question"])
            ms = (time.perf_counter() - t0) * 1000
            flags = [rel(h) for h in hits]
            row = {"question": item["question"], "method": name, "latency_ms": round(ms, 1),
                   "recall@k": recall_at_k(flags, n_rel, k), "mrr": mrr(flags)}
            if llm:
                row.update(_answer(item["question"], hits))
            rows.append(row)
            print(json.dumps(row), file=sys.stderr, flush=True)  # progress, and rows survive a crash
    return summarize(rows), rows


def summarize(rows: list[dict]) -> dict:
    out = {}
    for name in dict.fromkeys(r["method"] for r in rows):
        rs = [r for r in rows if r["method"] == name]
        lat = [r["latency_ms"] for r in rs]
        s = {"recall@k": statistics.mean(r["recall@k"] for r in rs), "mrr": statistics.mean(r["mrr"] for r in rs),
             "latency_ms_mean": statistics.mean(lat), "latency_ms_p50": statistics.median(lat)}
        if "status" in rs[0]:
            scored = [r["faithfulness"] for r in rs if r["faithfulness"] is not None]
            s["scored_rate"] = len(scored) / len(rs)  # answered, cited and judged
            # Over answered questions only: an abstention is not an unfaithful answer.
            s["faithfulness"] = statistics.mean(scored) if scored else 0.0
            s["statuses"] = dict(Counter(r["status"] for r in rs))
            s["models"] = dict(Counter(r["model"] for r in rs if r["model"]))
        out[name] = {m: round(v, 3) if isinstance(v, float) else v for m, v in s.items()}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=Path, default=HERE / "corpus")
    ap.add_argument("--dataset", type=Path, default=HERE / "dataset.jsonl")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--chunk-tokens", type=int, default=60)  # small notes need small chunks to be a real test
    ap.add_argument("--llm", action="store_true", help="also answer with each method and score faithfulness")
    ap.add_argument("--out", type=Path, help="write the summary and every per-question row as JSON")
    args = ap.parse_args()

    import torch

    from ..retrieval.models import BGEEmbedder, BGEReranker
    from ..retrieval.store import Store

    store, reranker = Store(BGEEmbedder(), path=":memory:"), BGEReranker()
    load(store, args.corpus, args.chunk_tokens)
    dataset = [json.loads(l) for l in args.dataset.read_text().splitlines() if l.strip()]
    summary, rows = evaluate(store, reranker, dataset, args.k, args.llm)
    results = {"k": args.k, "questions": len(dataset), "chunks": len(store._project_bm25(PROJECT)[1]),
               "chunk_words": args.chunk_tokens, "embed_model": config.EMBED_MODEL,
               "rerank_model": config.RERANK_MODEL,
               "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
               "date": time.strftime("%Y-%m-%d"), "results": summary}
    print(json.dumps(results, indent=2))
    if args.out:
        args.out.write_text(json.dumps(dict(results, rows=rows), indent=2))


if __name__ == "__main__":
    main()
