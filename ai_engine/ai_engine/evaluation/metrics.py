import math


def recall_at_k(ranked_relevant: list[bool], total_relevant: int, k: int) -> float:
    return sum(ranked_relevant[:k]) / total_relevant if total_relevant else 0.0


def mrr(ranked_relevant: list[bool]) -> float:
    return next((1.0 / (i + 1) for i, r in enumerate(ranked_relevant) if r), 0.0)


def faithfulness(claims: list[dict]) -> float:
    """Share of an answer's claims the verifier judged supported (partial counts half)."""
    if not claims:
        return 0.0
    return sum({"supported": 1.0, "partial": 0.5}.get(c["verdict"], 0.0) for c in claims) / len(claims)


def precision_at_k(ranked_relevant: list[bool], k: int) -> float:
    return sum(ranked_relevant[:k]) / k if k else 0.0


def ndcg_at_k(ranked_relevant: list[bool], total_relevant: int, k: int) -> float:
    """Binary-relevance NDCG: gain 1 / log2(rank + 1), divided by the gain of a perfect top k."""
    dcg = sum(1 / math.log2(i + 2) for i, r in enumerate(ranked_relevant[:k]) if r)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(total_relevant, k)))
    return dcg / ideal if ideal else 0.0
