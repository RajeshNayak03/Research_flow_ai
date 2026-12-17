"""SciFact (Wadden et al., 2020): a public, expert-annotated set of scientific claims, run through our retrieval and
fact-check (workflow §17: compare methods on a human-validated set, not only on our own questions).

    python -m ai_engine.evaluation.scifact                       # retrieval over all 5,183 abstracts, dev claims
    python -m ai_engine.evaluation.scifact --llm --claims 100    # also label claims: supported/contradicted/insufficient
    python -m ai_engine.evaluation.scifact --out results/scifact.json

The data (CC BY-NC 2.0) is downloaded once from the authors' release and cached; it is not stored in the repo.
Retrieval is scored per document: a hit is any passage of an abstract annotated as evidence for the claim.
Claims with no evidence (NEI) only count for the fact-check label, where the right answer is "insufficient".
"""
import argparse
import json
import random
import statistics
import sys
import tarfile
import time
import urllib.request
from collections import Counter
from pathlib import Path

from .. import config, prompts
from ..ingestion import Page, chunk_pages
from .metrics import mrr, ndcg_at_k, recall_at_k
from .run_eval import PROJECT, methods

URL = "https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz"
CACHE = Path.home() / ".cache" / "researchflow" / "scifact"
GOLD = {"SUPPORT": "supported", "CONTRADICT": "contradicted"}


def fetch(cache: Path = CACHE) -> Path:
    """Download and unpack the release once; returns the folder holding corpus.jsonl and claims_*.jsonl."""
    data = cache / "data"
    if not (data / "corpus.jsonl").is_file():
        cache.mkdir(parents=True, exist_ok=True)
        tgz = cache / "data.tar.gz"
        urllib.request.urlretrieve(URL, tgz)
        with tarfile.open(tgz) as t:
            t.extractall(cache, members=[m for m in t.getmembers() if m.name.startswith("data/") and m.isfile()],
                         filter="data")
    return data


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def gold_label(claim: dict) -> str:
    """One label per claim: the label its evidence sets agree on, "insufficient" with no evidence."""
    labels = {s["label"] for sets in claim["evidence"].values() for s in sets}
    return GOLD[labels.pop()] if len(labels) == 1 else "mixed" if labels else "insufficient"


def load(store, corpus: list[dict], chunk_tokens: int) -> None:
    for d in corpus:
        text = d["title"] + "\n\n" + " ".join(d["abstract"])
        store.add(PROJECT, str(d["doc_id"]), d["title"][:200], chunk_pages([Page(1, text)], chunk_tokens, chunk_tokens // 5))


def subset(corpus: list[dict], claims: list[dict], docs: int | None, seed: int = 0) -> list[dict]:
    """All abstracts, or the evidence and cited abstracts of the claims plus random others up to `docs`."""
    if not docs or docs >= len(corpus):
        return corpus
    need = {int(i) for c in claims for i in list(c["evidence"]) + c.get("cited_doc_ids", [])}
    rest = [d for d in corpus if d["doc_id"] not in need]
    random.Random(seed).shuffle(rest)
    return [d for d in corpus if d["doc_id"] in need] + rest[:max(0, docs - len(need))]


def evaluate(store, reranker, claims: list[dict], k: int = 5, llm: bool = False) -> tuple[dict, list]:
    from ..agents.evidence import fact_check
    from ..rag.citations import label

    fns = methods(store, reranker, k)
    for fn in fns.values():
        fn("warm up")
    rows = []
    for c in claims:
        rel_docs = set(c["evidence"])
        for name, fn in fns.items():
            t0 = time.perf_counter()
            hits = fn(c["claim"])
            row = {"id": c["id"], "method": name, "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
                   "gold": gold_label(c)}
            if rel_docs:
                flags, seen = [], set()
                for h in hits:  # document-level: the first passage of a relevant abstract counts, repeats don't
                    flags.append(h["doc_id"] in rel_docs and h["doc_id"] not in seen)
                    seen.add(h["doc_id"])
                n = min(len(rel_docs), k)
                row.update({"recall@k": recall_at_k(flags, n, k), "mrr": mrr(flags), "ndcg@k": ndcg_at_k(flags, n, k)})
            if llm:
                try:
                    out = fact_check(c["claim"], label(hits), allow_cloud=True)
                    row.update(predicted=out["verdict"], verifier_failed=out.get("verifier_failed", False),
                               model=(out.get("model") or {}).get("model"))
                except Exception as e:  # counted, not scored
                    row.update(predicted=None, error=str(e)[:300])
            rows.append(row)
            print(json.dumps(row), file=sys.stderr, flush=True)
    return summarize(rows), rows


def summarize(rows: list[dict]) -> dict:
    out = {}
    for name in dict.fromkeys(r["method"] for r in rows):
        rs = [r for r in rows if r["method"] == name]
        ret = [r for r in rs if "recall@k" in r]
        s = {m: statistics.mean(r[m] for r in ret) for m in ("recall@k", "mrr", "ndcg@k") if ret}
        s.update(latency_ms_mean=statistics.mean(r["latency_ms"] for r in rs),
                 latency_ms_p50=statistics.median(r["latency_ms"] for r in rs))
        judged = [r for r in rs if r.get("predicted") and not r.get("verifier_failed") and r["gold"] != "mixed"]
        if judged:
            s["label_accuracy"] = statistics.mean(r["predicted"] == r["gold"] for r in judged)
            s["judged"] = len(judged)
            s["confusion"] = dict(Counter(f"{r['gold']}->{r['predicted']}" for r in judged))
            s["models"] = dict(Counter(r["model"] for r in judged if r.get("model")))
        out[name] = {m: round(v, 3) if isinstance(v, float) else v for m, v in s.items()}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, help="folder with corpus.jsonl and claims_dev.jsonl (default: download)")
    ap.add_argument("--claims", type=int, help="first N dev claims (default: all 300)")
    ap.add_argument("--docs", type=int, help="index only the needed abstracts plus random others up to N")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--chunk-tokens", type=int, default=400)
    ap.add_argument("--llm", action="store_true", help="also fact-check each claim against its top-k passages")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    if args.llm:  # fact_check turns any model error into "verifier failed", so check the gateway imports first
        try:
            import llm_gateway  # noqa: F401
        except ImportError as e:
            raise SystemExit(f"--llm needs the llm_gateway package: add the repository root to PYTHONPATH ({e})")

    import torch

    from ..retrieval.models import BGEEmbedder, BGEReranker, _embedder
    from ..retrieval.store import Store

    data = args.data or fetch()
    claims = read_jsonl(data / "claims_dev.jsonl")[:args.claims]
    corpus = subset(read_jsonl(data / "corpus.jsonl"), claims, args.docs)
    store, reranker = Store(BGEEmbedder(), path=":memory:"), BGEReranker()
    load(store, corpus, args.chunk_tokens)
    summary, rows = evaluate(store, reranker, claims, args.k, args.llm)
    results = {"dataset": "SciFact dev (Wadden et al., 2020)", "k": args.k, "claims": len(claims),
               "claims_with_evidence": sum(bool(c["evidence"]) for c in claims), "abstracts": len(corpus),
               "gold_labels": dict(Counter(gold_label(c) for c in claims)),
               "embed_model": config.EMBED_MODEL, "rerank_model": config.RERANK_MODEL,
               "device": torch.cuda.get_device_name(0) if _embedder().device.type == "cuda" else "cpu",
               "prompt_version": prompts.VERSION, "date": time.strftime("%Y-%m-%d"), "results": summary}
    print(json.dumps(results, indent=2))
    if args.out:
        args.out.write_text(json.dumps(dict(results, rows=rows), indent=2))


if __name__ == "__main__":
    main()
