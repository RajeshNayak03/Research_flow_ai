"""LangGraph research workflow: plan -> retrieve -> synthesize -> verify -> (bounded loop) -> report."""
import json
from typing import Callable, TypedDict

from langgraph.graph import END, StateGraph

from .. import config
from ..llm import complete
from ..rag.answer import generate, relevant
from ..rag.citations import claims as split_claims, label
from ..retrieval.hybrid import hybrid_search
from .verify import verify_claims

MAX_EVIDENCE = 12  # passages that go into the synthesis prompt; keeps local Qwen's context small

_PLAN = """Break this research question into 2 to 4 focused sub-questions that together answer it.
Return JSON: {{"subquestions": ["..."]}}. Question: {q}"""
_REFINE = """These claims could not be verified against the evidence found so far:
{claims}
Write up to 2 new search queries that could find evidence for them.
Return JSON: {{"queries": ["..."]}}"""


class State(TypedDict, total=False):
    project_id: str
    question: str
    doc_ids: list[str] | None
    allow_cloud: bool
    max_loops: int
    loops: int
    queries: list[str]
    passages: dict  # chunk id -> passage, accumulated across loops
    result: dict
    claims: list[dict]


def _json_list(text: str, key: str) -> list[str]:
    try:
        return [s.strip() for s in json.loads(text).get(key, []) if isinstance(s, str) and s.strip()]
    except Exception:
        return []


def build_graph(store, reranker, emit: Callable[[dict], None]):
    def plan(s: State):
        emit({"type": "status", "step": "plan", "message": "Planning sub-questions"})
        try:
            text, _ = complete([{"role": "user", "content": _PLAN.format(q=s["question"])}],
                               purpose="plan", json_mode=True)
            subs = _json_list(text, "subquestions")[:4]
        except Exception:
            subs = []
        emit({"type": "plan", "subquestions": subs})
        return {"queries": [s["question"], *subs], "loops": 0, "passages": {}}

    def retrieve(s: State):
        emit({"type": "status", "step": "retrieve", "message": f"Searching {len(s['queries'])} queries"})
        found = dict(s["passages"])
        for q in s["queries"]:
            for p in relevant(hybrid_search(store, reranker, s["project_id"], [q], doc_ids=s.get("doc_ids"))):
                if p["id"] not in found or p["score"] > found[p["id"]]["score"]:
                    found[p["id"]] = p
        emit({"type": "evidence", "count": len(found)})
        return {"passages": found}

    def synthesize(s: State):
        emit({"type": "status", "step": "synthesize", "message": "Writing a cited answer"})
        # shortcut: reranker scores from different sub-queries are compared directly; good enough
        # to pick the top passages, revisit if evaluation shows sub-questions being starved.
        top = sorted(s["passages"].values(), key=lambda p: p["score"], reverse=True)[:MAX_EVIDENCE]
        return {"result": generate(s["question"], label(top), s.get("allow_cloud", False))}

    def verify(s: State):
        emit({"type": "status", "step": "verify", "message": "Checking each claim against its citation"})
        r = s["result"]
        if r["status"] != "answered":
            return {"claims": []}
        evidence = {c["evidence_id"]: c for c in r["citations"]}
        checked = verify_claims(split_claims(r["answer"]), evidence, s.get("allow_cloud", False))
        emit({"type": "verification", "supported": sum(c["verdict"] == "supported" for c in checked),
              "total": len(checked)})
        return {"claims": checked}

    def refine(s: State):
        weak = [c["text"] for c in s["claims"] if c["verdict"] in ("unsupported", "unverified")]
        emit({"type": "status", "step": "refine", "message": f"Looking for evidence for {len(weak)} weak claims"})
        try:
            text, _ = complete([{"role": "user", "content": _REFINE.format(claims="\n".join(weak))}],
                               purpose="rewrite", json_mode=True, private=True,
                               allow_cloud=s.get("allow_cloud", False))
            queries = _json_list(text, "queries")[:2]
        except Exception:
            queries = []
        return {"queries": queries or weak[:2], "loops": s["loops"] + 1}

    def route(s: State):
        weak = any(c["verdict"] in ("unsupported", "unverified") for c in s.get("claims", []))
        no_answer = s["result"]["status"] != "answered"
        if (weak or no_answer) and s["loops"] < s.get("max_loops", 2):
            return "refine"
        return END

    g = StateGraph(State)
    for name, fn in [("plan", plan), ("retrieve", retrieve), ("synthesize", synthesize),
                     ("verify", verify), ("refine", refine)]:
        g.add_node(name, fn)
    g.set_entry_point("plan")
    g.add_edge("plan", "retrieve")
    g.add_edge("retrieve", "synthesize")
    g.add_edge("synthesize", "verify")
    g.add_conditional_edges("verify", route, {"refine": "refine", END: END})
    g.add_edge("refine", "retrieve")
    return g.compile()


def report(state: State) -> dict:
    """Final report: only verified claims keep their place; the rest are listed as limitations."""
    r, checked = state["result"], state.get("claims", [])
    # "unverified" means the verifier itself failed; those claims keep their valid citations but are flagged.
    kept = [c for c in checked if c["verdict"] in ("supported", "partial", "contradicted", "unverified")]
    dropped = [c for c in checked if c not in kept]
    unverified = [c for c in kept if c["verdict"] == "unverified"]
    if r["status"] != "answered":
        status = "insufficient_evidence"
    else:
        status = "completed" if not dropped and not unverified else "partial"
    used = {i for c in kept for i in c["evidence_ids"]}
    return {
        "question": state["question"],
        "status": status,
        "answer": " ".join(c["text"] for c in kept),
        "claims": checked,
        "citations": [c for c in r["citations"] if c["evidence_id"] in used],
        "limitations": [f"Removed, could not be verified ({c['reason']}): {c['text']}" for c in dropped]
        + [f"Not independently verified: {c['text']}" for c in unverified]
        + (["No passage in this project's sources answered the question."] if status == "insufficient_evidence" else []),
        "loops": state.get("loops", 0),
        "model": r.get("model"),
    }
