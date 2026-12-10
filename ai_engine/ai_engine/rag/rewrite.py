import json

from ..llm import complete

_PROMPT = """Rewrite the research question into up to {n} short search queries that would find
relevant passages: synonyms, expanded acronyms, or the sub-parts of a multi-part question.
Return JSON: {{"queries": ["..."]}}. Question: {q}"""


def rewrite_query(question: str, n: int = 2) -> list[str]:
    """Original question first, then rewrites. Falls back to the original on any model error."""
    try:
        text, _ = complete([{"role": "user", "content": _PROMPT.format(n=n, q=question)}],
                           purpose="rewrite", json_mode=True)
        extra = [q.strip() for q in json.loads(text).get("queries", []) if isinstance(q, str) and q.strip()]
    except Exception:
        extra = []
    seen, out = set(), []
    for q in [question, *extra[:n]]:
        if q.lower() not in seen:
            seen.add(q.lower())
            out.append(q)
    return out
