"""Answer a question from retrieved passages, citing [E#] ids that map to exact page passages."""
from .. import config
from ..llm import complete
from .citations import citation_list, context_block, strip_invalid
from .. import prompts

INSUFFICIENT = "INSUFFICIENT_EVIDENCE"
SYSTEM = prompts.get("answer_system")
# Extra rules per research mode (MS §5.3); the citation rules above always apply.
MODE_RULES = {
    "comparative": "- Compare the items side by side: for each point, say how each item differs or agrees, with citations.\n"
                   "- Do not declare an overall winner unless the evidence states one.",
    "technical": "- Keep exact identifiers: function, class and API names, versions, commands and file paths, in `backticks`.\n"
                 "- Do not invent APIs, parameters or version numbers that are not in the evidence.",
}


def relevant(passages: list[dict]) -> list[dict]:
    """Drop passages the reranker scored as irrelevant (only when reranker scores are present)."""
    return [p for p in passages if not p.get("reranked") or p["score"] >= config.MIN_RERANK_SCORE]


def generate(question: str, evidence: list[dict], allow_cloud: bool = False, mode: str | None = None) -> dict:
    """evidence must already carry evidence_id labels. Returns answer, citations, status, model meta."""
    if not evidence:
        return {"answer": "", "citations": [], "status": "insufficient_evidence", "model": None,
                "invalid_citations": []}
    system = SYSTEM + ("\n" + MODE_RULES[mode] if mode in MODE_RULES else "")
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": f"Evidence:\n{context_block(evidence)}\n\nQuestion: {question}"}]
    text, meta = complete(messages, purpose="answer", private=True, allow_cloud=allow_cloud)
    text = text.strip()
    if text.startswith(INSUFFICIENT):
        return {"answer": "", "citations": [], "status": "insufficient_evidence", "model": meta,
                "invalid_citations": []}
    text, invalid = strip_invalid(text, {e["evidence_id"] for e in evidence})
    cites = citation_list(text, evidence)
    return {"answer": text, "citations": cites,
            "status": "answered" if cites else "uncited",  # text with no valid citation is not grounded
            "model": meta, "invalid_citations": invalid}
