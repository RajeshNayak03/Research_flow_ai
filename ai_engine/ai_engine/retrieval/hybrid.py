"""Hybrid retrieval: BM25 + dense, fused with RRF, then cross-encoder reranking."""
from .. import config
from .fusion import rrf


def hybrid_search(store, reranker, project_id: str, queries: list[str], k: int = config.FINAL_K,
                  doc_ids=None, rerank: bool = True, graph=None) -> list[dict]:
    """queries[0] is the user's question; the rest are rewrites. Returns passages with scores.
    graph(query) -> passage ids from the project's knowledge graph (workflow §6 "optional graph retrieval"):
    a third ranked list fused with BM25 and dense, so graph hits still go through the reranker."""
    rankings, by_id = [], {}
    if graph is not None:
        hits = store.points(project_id, graph(queries[0]), doc_ids)
        if hits:
            rankings.append([h["id"] for h in hits])
            by_id.update((h["id"], h) for h in hits)
    for q in queries:
        for hits in (store.sparse(project_id, q, config.CANDIDATES, doc_ids),
                     store.dense(project_id, q, config.CANDIDATES, doc_ids)):
            rankings.append([h["id"] for h in hits])
            by_id.update((h["id"], h) for h in hits)
    fused = rrf(rankings, config.RRF_K)
    candidates = [dict(by_id[i], rrf_score=s) for i, s in fused[:config.RERANK_TOP if rerank else k]]
    if not rerank or not candidates:
        return [dict(c, score=c["rrf_score"]) for c in candidates]
    # Rerank against the original question, not the rewrites.
    scores = reranker.score(queries[0], [c["text"] for c in candidates])
    ranked = sorted((dict(c, score=s, reranked=True) for c, s in zip(candidates, scores)),
                    key=lambda c: c["score"], reverse=True)
    return ranked[:k]
