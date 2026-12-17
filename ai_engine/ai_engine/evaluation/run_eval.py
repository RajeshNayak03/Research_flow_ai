"""Compare BM25, dense, hybrid (RRF) and hybrid+rerank on a labelled set.

    python -m ai_engine.evaluation.run_eval                       # retrieval metrics + latency, real BGE models
    python -m ai_engine.evaluation.run_eval --llm --out res.json  # also answer, score faithfulness and abstention

benchmark.jsonl (the default) has 152 questions over 14 short notes: 126 answerable and 26 whose answer is not in
the notes ({"question", "answerable": false}), which test abstention. dataset.jsonl is its first 66 questions, kept
unchanged because the CI gate's baselines were measured on it. All were written by the developer: a regression
benchmark, not a human-validated one (the same person wrote the notes and the questions).
Swap in --corpus/--dataset for a real one.
"""
import argparse
import json
import statistics
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

from .. import config, prompts
from ..ingestion import chunk_pages, parse
from ..retrieval.hybrid import hybrid_search
from ..rag.answer import relevant
from .metrics import faithfulness, mrr, ndcg_at_k, precision_at_k, recall_at_k

HERE = Path(__file__).parent
PROJECT = "eval"


def load(store, corpus: Path, chunk_tokens: int) -> None:
    for f in sorted(corpus.iterdir()):
        store.add(PROJECT, f.name, f.name, chunk_pages(parse(f), chunk_tokens, chunk_tokens // 5))


def methods(store, reranker, k: int, llm: bool = False) -> dict:
    """Each method as question -> top-k passages, called separately so its latency is its own.
    With llm, also hybrid+rerank searched with the question plus a HyDE passage (its latency includes that call)."""
    out = {"bm25": lambda q: store.sparse(PROJECT, q, k),
           "dense": lambda q: store.dense(PROJECT, q, k),
           "hybrid": lambda q: hybrid_search(store, reranker, PROJECT, [q], k, rerank=False),
           "hybrid+rerank": lambda q: hybrid_search(store, reranker, PROJECT, [q], k)}
    if llm:
        from ..rag.rewrite import hyde_passage
        out["hyde+rerank"] = lambda q: hybrid_search(store, reranker, PROJECT, [q, *filter(None, [hyde_passage(q)])], k)
    return out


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
    fns = methods(store, reranker, k, llm)
    for fn in fns.values():
        fn("warm up")  # model loading and the BM25 build are not query latency
    rows = []
    for item in dataset:
        answerable = item.get("answerable", True)
        if answerable:
            rel = lambda h: h["doc_id"] == item["doc"] and item["contains"].lower() in h["text"].lower()
            n_rel = sum(rel(c) for c in chunks)
            assert n_rel, f"no chunk contains the answer for: {item['question']}"
        for name, fn in fns.items():
            t0 = time.perf_counter()
            hits = fn(item["question"])
            ms = (time.perf_counter() - t0) * 1000
            row = {"question": item["question"], "method": name, "latency_ms": round(ms, 1), "answerable": answerable}
            if answerable:
                flags = [rel(h) for h in hits]
                row.update({"recall@k": recall_at_k(flags, n_rel, k), "mrr": mrr(flags),
                            "precision@k": precision_at_k(flags, k), "ndcg@k": ndcg_at_k(flags, n_rel, k)})
            if any(h.get("reranked") for h in hits):  # the reranker threshold is the retrieval-side abstention
                row["filtered_all"] = not relevant(hits)
            if llm:
                row.update(_answer(item["question"], hits))
            rows.append(row)
            print(json.dumps(row), file=sys.stderr, flush=True)  # progress, and rows survive a crash
    return summarize(rows), rows


def summarize(rows: list[dict]) -> dict:
    out = {}
    for name in dict.fromkeys(r["method"] for r in rows):
        rs = [r for r in rows if r["method"] == name]
        ans = [r for r in rs if r.get("answerable", True)]  # retrieval metrics need a known relevant passage
        none = [r for r in rs if not r.get("answerable", True)]
        lat = [r["latency_ms"] for r in rs]
        s = {m: statistics.mean(r[m] for r in ans) for m in ("recall@k", "mrr", "precision@k", "ndcg@k") if ans}
        s.update(latency_ms_mean=statistics.mean(lat), latency_ms_p50=statistics.median(lat))
        if none:
            s["no_answer_questions"] = len(none)
        if "filtered_all" in rs[0]:
            # Share of no-answer questions where every passage fell below the reranker threshold (correct), and of
            # answerable ones where it wrongly did.
            if none:
                s["no_answer_filtered"] = statistics.mean(r["filtered_all"] for r in none)
            if ans:
                s["answerable_filtered"] = statistics.mean(r["filtered_all"] for r in ans)
        if "status" in rs[0]:
            judged = [r for r in rs if r["status"] != "error"]
            if judged:  # abstaining is right exactly when the answer is not in the corpus
                s["abstention_accuracy"] = statistics.mean(
                    (r["status"] == "insufficient_evidence") != r.get("answerable", True) for r in judged)
            if none and (nj := [r for r in none if r["status"] != "error"]):
                s["no_answer_abstained"] = statistics.mean(r["status"] == "insufficient_evidence" for r in nj)
            scored = [r["faithfulness"] for r in rs if r["faithfulness"] is not None]
            s["scored_rate"] = len(scored) / len(rs)  # answered, cited and judged
            # Over answered questions only: an abstention is not an unfaithful answer.
            s["faithfulness"] = statistics.mean(scored) if scored else 0.0
            s["statuses"] = dict(Counter(r["status"] for r in rs))
            s["models"] = dict(Counter(r["model"] for r in rs if r["model"]))
        out[name] = {m: round(v, 3) if isinstance(v, float) else v for m, v in s.items()}
    return out


def check_llm():
    """Fail fast before --llm: the agents turn any model error into "verifier failed" rows, hiding the cause."""
    try:
        import llm_gateway
    except ImportError as e:
        if e.name == "llm_gateway":
            raise SystemExit(f"--llm needs the llm_gateway package: add the repository root to PYTHONPATH ({e})")
        raise SystemExit(f"--llm: llm_gateway is on the path but its dependency {e.name!r} is missing: "
                         f"pip install -r llm_gateway/requirements.txt ({e})")
    from llm_gateway import config as gw
    route = llm_gateway.targets(private=True, allow_cloud=True)  # the route the benchmarks' calls take
    local = [t.model for t in route if t.provider == "local" and t.model.startswith("ollama")]
    if not local:
        return
    want = local[0].split("/", 1)[-1]
    want = want if ":" in want else want + ":latest"
    try:
        with urllib.request.urlopen(f"{gw.OLLAMA_BASE.rstrip('/')}/api/tags", timeout=3) as r:
            have = {m["name"] for m in json.load(r).get("models", [])}
        problem = None if want in have else f"Ollama at {gw.OLLAMA_BASE} has no model {want!r}: run `ollama pull {want}`"
    except (OSError, ValueError) as e:
        problem = f"Ollama is not reachable at {gw.OLLAMA_BASE} ({e}): start it with `ollama serve` or set OLLAMA_BASE"
    if problem and len(route) == 1:
        raise SystemExit(f"--llm: {problem}")
    if problem:  # Gemini is tried first, so the run can still work, but nothing catches a Gemini failure
        print(f"warning: {problem}; calls that Gemini fails will fail too", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=Path, default=HERE / "corpus")
    ap.add_argument("--dataset", type=Path, default=HERE / "benchmark.jsonl")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--chunk-tokens", type=int, default=60)  # small notes need small chunks to be a real test
    ap.add_argument("--llm", action="store_true", help="also answer with each method and score faithfulness")
    ap.add_argument("--out", type=Path, help="write the summary and every per-question row as JSON")
    args = ap.parse_args()
    if args.llm:
        check_llm()

    import torch

    from ..retrieval.models import BGEEmbedder, BGEReranker, _embedder
    from ..retrieval.store import Store

    store, reranker = Store(BGEEmbedder(), path=":memory:"), BGEReranker()
    load(store, args.corpus, args.chunk_tokens)
    dataset = [json.loads(l) for l in args.dataset.read_text().splitlines() if l.strip()]
    summary, rows = evaluate(store, reranker, dataset, args.k, args.llm)
    results = {"k": args.k, "questions": len(dataset),
               "no_answer_questions": sum(not d.get("answerable", True) for d in dataset), "chunks": len(store._project_bm25(PROJECT)[1]),
               "chunk_words": args.chunk_tokens, "embed_model": config.EMBED_MODEL,
               "rerank_model": config.RERANK_MODEL,
               # the device the models actually ran on (RF_DEVICE=cpu keeps them off a GPU that exists)
               "device": torch.cuda.get_device_name(0) if _embedder().device.type == "cuda" else "cpu",
               "prompt_version": prompts.VERSION,
               "date": time.strftime("%Y-%m-%d"), "results": summary}
    print(json.dumps(results, indent=2))
    if args.out:
        args.out.write_text(json.dumps(dict(results, rows=rows), indent=2))


if __name__ == "__main__":
    main()
