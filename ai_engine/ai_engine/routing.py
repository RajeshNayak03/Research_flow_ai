"""Intent routing (workflow §4 "Classify into quick answer, deep research, ... technical research", §7 Adaptive).

Only the question goes to the model (the light one), never document text. Rules decide when no model answers,
and deterministic checks have the last word: document-only needs documents, so it is never picked without them.
"""
import json
import re

from .llm import complete

MODES = ("quick", "document", "deep", "academic", "comparative", "technical", "fact_check", "data")

_PROMPT = """Classify a research request into one mode:
- quick: a short factual question one search can answer
- document: answer only from the user's uploaded files ("in my files", "this paper", "the uploaded report")
- deep: a broad question that needs several sub-questions and checked claims
- academic: asks for scholarly papers, studies or the literature
- comparative: compares two or more technologies, products, studies, methods or viewpoints
- technical: about code, APIs, software documentation, algorithms or system design
- fact_check: asks whether a specific claim or statement is true
- data: asks to analyse a dataset, compute statistics or draw charts
The user {docs}.
Also extract what is stated, and list assumptions you had to make (empty if none).
Return JSON: {{"mode": "...", "reason": "<one short sentence>", "objective": "...", "entities": ["..."],
"timeframe": "<or empty>", "assumptions": ["..."]}}

Request: {q}"""

_RULES = [  # first match wins; used only when the model gives no usable answer
    ("fact_check", r"^(is it true|is it a fact|fact[- ]check|verify|true or false)|\b(is (this|the|that) claim)\b"),
    ("data", r"\b(dataset|csv|spreadsheet|xlsx|correlation|regression|plot|chart|statistic)"),
    ("comparative", r"\b(compare|comparison|versus|vs\.?|difference between|differences between|better than|pros and cons)\b"),
    ("technical", r"\b(code|api|sdk|library|function|python|javascript|typescript|java|algorithm|implementation|"
                  r"framework|endpoint|bug|stack trace|install|config|docker|kubernetes)\b"),
    ("academic", r"\b(papers?|studies|study|literature|peer[- ]reviewed|journals?|systematic review|meta-analysis)\b"),
    ("document", r"\b(my (files?|documents?|uploads?|pdfs?)|the uploaded|this (paper|document|report|pdf))\b"),
]


def rules(question: str) -> tuple[str, str]:
    q = question.lower()
    for mode, pattern in _RULES:
        if re.search(pattern, q):
            return mode, f"The question mentions {re.search(pattern, q).group(0).strip()!r}."
    if len(q.split()) > 18 or q.count("?") > 1 or " and " in q:
        return "deep", "A broad or multi-part question."
    return "quick", "A short question."


def route(question: str, has_documents: bool) -> dict:
    """{mode, reason, objective, entities, timeframe, assumptions, by: model | rules}. The user can override it."""
    out = None
    try:
        docs = "has uploaded documents in this project" if has_documents else "has not uploaded any documents"
        text, _ = complete([{"role": "user", "content": _PROMPT.format(q=question, docs=docs)}], purpose="plan",
                           json_mode=True)
        data = json.loads(text)
        if data.get("mode") in MODES:
            strs = lambda v: [s.strip() for s in v if isinstance(s, str) and s.strip()][:6] if isinstance(v, list) else []  # noqa: E731
            out = {"mode": data["mode"], "reason": str(data.get("reason") or "")[:300],
                   "objective": str(data.get("objective") or question)[:500], "entities": strs(data.get("entities")),
                   "timeframe": str(data.get("timeframe") or "")[:100], "assumptions": strs(data.get("assumptions")),
                   "by": "model"}
    except Exception:
        pass
    if out is None:
        mode, reason = rules(question)
        out = {"mode": mode, "reason": reason, "objective": question, "entities": [], "timeframe": "",
               "assumptions": [], "by": "rules"}
    if out["mode"] == "document" and not has_documents:
        # Never route to document-only without documents; a quick answer says it has no sources.
        out.update(mode="quick", assumptions=[*out["assumptions"], "No documents are uploaded yet, so this is answered "
                                              "without your files. Upload them and choose Document research to limit it."])
    return out
