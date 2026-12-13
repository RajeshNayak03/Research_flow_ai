"""Literature review (workflow §9): themes across sources, research gaps, and screening against criteria.
Passages are grouped in code from their embeddings; the model only names groups, proposes gaps and screening
decisions, and every passage id it returns is checked here."""
import numpy as np

from ..rag.citations import cited_ids, strip_invalid
from .evidence import DATA_NOTE, _ask, _items

MAX_THEMES = 6

_NAME = """Each group below holds passages from different sources that are about a similar topic. For each group,
give a short theme name (2 to 6 words) and a one or two sentence summary of what the sources say, citing passages
like [E1]. Cite only passages from that group. {note}
Return JSON: {{"themes": [{{"group": 1, "name": "...", "summary": "... [E1]"}}]}}

{groups}"""

_GAPS = """These are the themes found in {n} sources of a literature review. Suggest up to 4 research gaps: questions
or angles these sources leave open (a population, method, setting or outcome they don't cover, or a theme only one
source addresses). Base each gap only on the themes below. {note}
Return JSON: {{"gaps": [{{"gap": "<one sentence>", "why": "<which themes show it, short>", "themes": [1, 2]}}]}}

{themes}"""

_SCREEN = """Screen this source for a literature review against the criteria. Decide "include" if it meets every
inclusion criterion and no exclusion criterion, "exclude" if it clearly fails one (name it), and "unsure" if the
passages don't say enough. Cite the passage your decision rests on. {note}
Return JSON: {{"decision": "include|exclude|unsure", "criterion": "<the criterion that decided it, copied>",
"reason": "<one short sentence>", "evidence_id": "E1"}}

Inclusion criteria:
{inc}
Exclusion criteria:
{exc}

Source: {title}

{items}"""


def cluster(vectors: list[list[float]], k: int) -> list[int]:
    """k-means on unit vectors (cosine), farthest-point start so the result is deterministic."""
    x = np.asarray(vectors, dtype=float)
    x /= np.linalg.norm(x, axis=1, keepdims=True) + 1e-9
    k = max(1, min(k, len(x)))
    centres = [0]
    for _ in range(1, k):
        centres.append(int(np.argmin(np.max(x @ x[centres].T, axis=1))))
    c = x[centres]
    for _ in range(20):
        assign = np.argmax(x @ c.T, axis=1)
        new = np.array([x[assign == j].mean(axis=0) if (assign == j).any() else c[j] for j in range(k)])
        new /= np.linalg.norm(new, axis=1, keepdims=True) + 1e-9
        if np.allclose(new, c):
            break
        c = new
    return [int(a) for a in assign]


def themes(evidence: list[dict], vectors: list[list[float]], allow_cloud: bool = False) -> list[dict]:
    """evidence: labelled passages, vectors: their embeddings. Returns [{name, summary, evidence_ids}] for groups
    that span at least two documents, largest first. A summary citing a passage outside its group loses that
    citation; one left with no citation is dropped (the group and its passages stay)."""
    if len({e["doc_id"] for e in evidence}) < 2:
        return []
    k = min(MAX_THEMES, max(1, round((len(evidence) / 3) ** 0.5)))  # ~3 passages a source: 4 sources -> 2 themes
    groups: dict[int, list[dict]] = {}
    for e, g in zip(evidence, cluster(vectors, k)):
        groups.setdefault(g, []).append(e)
    kept = sorted((g for g in groups.values() if len({e["doc_id"] for e in g}) >= 2), key=len, reverse=True)
    if not kept:
        return []
    block = "\n\n".join(f"Group {n}:\n{_items(g)}" for n, g in enumerate(kept, start=1))
    raw = _ask(_NAME.format(note=DATA_NOTE, groups=block), "verify", allow_cloud)
    named = {t.get("group"): t for t in raw.get("themes", []) if isinstance(t, dict)} \
        if isinstance(raw.get("themes"), list) else {}
    out = []
    for n, g in enumerate(kept, start=1):
        t = named.get(n, {})
        ids = {e["evidence_id"] for e in g}
        summary, _ = strip_invalid(str(t.get("summary") or "").strip(), ids)
        out.append({"name": str(t.get("name") or "").strip()[:80] or f"Theme {n}",
                    "summary": summary if cited_ids(summary) else "",
                    "evidence_ids": [e["evidence_id"] for e in g]})
    return out


def gaps(found: list[dict], n_sources: int, allow_cloud: bool = False) -> list[dict]:
    """Model-suggested gaps from the named themes. Each must point at a real theme number."""
    if not found:
        return []
    block = "\n".join(f"Theme {n}: {t['name']}. {t['summary']}" for n, t in enumerate(found, start=1))
    raw = _ask(_GAPS.format(n=n_sources, note=DATA_NOTE, themes=block), "verify", allow_cloud)
    out = []
    for g in raw.get("gaps", []) if isinstance(raw.get("gaps"), list) else []:
        if not isinstance(g, dict) or not str(g.get("gap") or "").strip():
            continue
        refs = [t for t in g.get("themes", []) if isinstance(t, int) and 1 <= t <= len(found)] \
            if isinstance(g.get("themes"), list) else []
        if refs:
            out.append({"gap": str(g["gap"]).strip(), "why": str(g.get("why") or "").strip(), "themes": refs})
    return out[:4]


def screen(title: str, evidence: list[dict], inclusion: list[str], exclusion: list[str],
           allow_cloud: bool = False) -> dict:
    """{decision, criterion, reason, evidence_id}. Anything the code can't check becomes "unsure": an exclusion
    must name one of the given criteria, and every decision must cite a passage it was shown."""
    by_id = {e["evidence_id"] for e in evidence}
    if not evidence:
        return {"decision": "unsure", "criterion": "", "reason": "No passages to screen.", "evidence_id": None}
    lines = lambda xs: "\n".join(f"- {x}" for x in xs) or "- (none)"  # noqa: E731
    raw = _ask(_SCREEN.format(note=DATA_NOTE, inc=lines(inclusion), exc=lines(exclusion), title=title,
                              items=_items(evidence)), "verify", allow_cloud)
    decision = raw.get("decision") if raw.get("decision") in ("include", "exclude", "unsure") else "unsure"
    crit = str(raw.get("criterion") or "").strip()
    eid = raw.get("evidence_id") if raw.get("evidence_id") in by_id else None
    reason = str(raw.get("reason") or "").strip() or ("screener unavailable" if not raw else "")
    known = [c.strip().lower() for c in exclusion if c.strip()]
    named = crit and any(c in crit.lower() or crit.lower() in c for c in known)  # copied, maybe trimmed
    if decision != "unsure" and (eid is None or (decision == "exclude" and not named)):
        decision, reason = "unsure", f"Needs your decision: the model's answer couldn't be checked ({reason or 'no reason'})."
    return {"decision": decision, "criterion": crit if decision != "unsure" else "", "reason": reason, "evidence_id": eid}
