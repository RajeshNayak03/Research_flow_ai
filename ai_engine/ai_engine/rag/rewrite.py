import json

from ..llm import complete
from .. import prompts

_PROMPT = prompts.get("rewrite_queries")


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


_STANDALONE = prompts.get("rewrite_standalone")


def standalone(question: str, history: list[dict], allow_cloud: bool = False) -> str:
    """Follow-up -> standalone question from the last turns (workflow §4: resolve follow-up references only from
    authorized memory). history: [{"role": "user"|"assistant", "content"}] from the same project only. Earlier
    answers quote private documents, so this goes to the local model unless the project allows cloud."""
    if not history:
        return question
    turns = "\n".join(f"{'User' if h['role'] == 'user' else 'Assistant'}: {h['content'][:1200]}" for h in history)
    try:
        text, _ = complete([{"role": "user", "content": _STANDALONE.format(history=turns, q=question)}],
                           purpose="rewrite", json_mode=True, private=True, allow_cloud=allow_cloud)
        out = json.loads(text).get("question")
        return out.strip() if isinstance(out, str) and out.strip() else question
    except Exception:
        return question
