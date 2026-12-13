import json

from .. import config, prompts
from ..llm import complete

_PROMPT = prompts.get("rewrite_queries")


_HYDE = prompts.get("rewrite_hyde")


def hyde_passage(question: str) -> str | None:
    """HyDE (workflow §6): a hypothetical answer passage used as one more search query, never as evidence.
    Only the question is sent, so the normal routing (cloud first) applies."""
    try:
        text, _ = complete([{"role": "user", "content": _HYDE.format(q=question)}], purpose="rewrite", json_mode=True)
        out = json.loads(text).get("passage")
        return out.strip()[:800] if isinstance(out, str) and out.strip() else None
    except Exception:
        return None


def rewrite_query(question: str, n: int = 2, hyde: bool | None = None) -> list[str]:
    """Original question first, then rewrites (and a HyDE passage when enabled). Falls back to the original on any
    model error. The reranker always scores against the original question, so a bad rewrite can't promote junk."""
    try:
        text, _ = complete([{"role": "user", "content": _PROMPT.format(n=n, q=question)}],
                           purpose="rewrite", json_mode=True)
        extra = [q.strip() for q in json.loads(text).get("queries", []) if isinstance(q, str) and q.strip()]
    except Exception:
        extra = []
    if config.HYDE if hyde is None else hyde:
        extra = extra[:n] + [p] if (p := hyde_passage(question)) else extra
        n += 1
    seen, out = set(), []
    for q in [question, *extra[:n]]:
        if q.lower() not in seen:
            seen.add(q.lower())
            out.append(q)
    return out


_STANDALONE = prompts.get("rewrite_standalone")


def standalone(question: str, history: list[dict], allow_cloud: bool = False, facts: list[str] | None = None) -> str:
    """Follow-up -> standalone question from the last turns (workflow §4: resolve follow-up references only from
    authorized memory). history: [{"role": "user"|"assistant", "content"}] from the same project only. Earlier
    answers quote private documents, so this goes to the local model unless the project allows cloud.
    facts: the project's long-term memory, things the user asked to remember (used to interpret, never as evidence)."""
    if not history and not facts:
        return question
    turns = "\n".join(f"{'User' if h['role'] == 'user' else 'Assistant'}: {h['content'][:1200]}" for h in history) or "(none)"
    known = "Facts the user asked you to remember about this project:\n" + "\n".join(f"- {f[:300]}" for f in facts) + "\n\n" \
        if facts else ""
    try:
        text, _ = complete([{"role": "user", "content": _STANDALONE.format(facts=known, history=turns, q=question)}],
                           purpose="rewrite", json_mode=True, private=True, allow_cloud=allow_cloud)
        out = json.loads(text).get("question")
        return out.strip() if isinstance(out, str) and out.strip() else question
    except Exception:
        return question
