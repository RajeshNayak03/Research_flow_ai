"""Literature review (workflow §9): themes across sources, research gaps, and screening against criteria.
Passages are grouped in code from their embeddings; the model only names groups, proposes gaps and screening
decisions, and every passage id it returns is checked here."""
import re

import numpy as np

from ..rag.citations import cited_ids, strip_invalid
from .evidence import DATA_NOTE, _ask, _items
from .. import prompts

MAX_THEMES = 6

_NAME = prompts.get("review_name_themes")

_GAPS = prompts.get("review_gaps")

_SCREEN = prompts.get("review_screen")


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


def _group_no(g) -> int | None:
    """1, "1" and "Group 1" all mean group 1."""
    m = re.search(r"\d+", str(g)) if g is not None else None
    return int(m.group()) if m else None


_LOOSE = re.compile(r"[\[(]?\b(E\d+(?:\s*(?:[,;]|[-–]|and)\s*E\d+)*)\b[\])]?")


def _bracket_ids(text: str) -> str:
    """Models write passage ids as [E1], (E1), E1, [E1; E2] or [E1-E3]; turn them all into [E1, E2, E3] so the
    citation check can read them instead of dropping the summary."""
    def fix(m):
        ids = []
        for part in re.split(r"\s*(?:[,;]|and)\s*", m.group(1)):
            r = re.fullmatch(r"E(\d+)\s*[-–]\s*E(\d+)", part)
            ids += [f"E{i}" for i in range(int(r[1]), int(r[2]) + 1)] if r and int(r[2]) - int(r[1]) < 20 else [part]
        return f"[{', '.join(ids)}]"
    return _LOOSE.sub(fix, text)


def themes(evidence: list[dict], vectors: list[list[float]], allow_cloud: bool = False) -> list[dict]:
    """evidence: labelled passages, vectors: their embeddings. Returns [{name, summary, evidence_ids}] for groups
    that span at least two documents, largest first. A summary citing a passage outside its group loses that
    citation; one left with no citation is dropped (the group and its passages stay)."""
    if len({e["doc_id"] for e in evidence}) < 2:
        return []
    # About one theme per two sources: 4 sources -> 2 themes, 9 -> 4 (the old square-root rule gave 9 sources 2 themes).
    k = min(MAX_THEMES, max(1, round(len({e["doc_id"] for e in evidence}) / 2)))
    groups: dict[int, list[dict]] = {}
    for e, g in zip(evidence, cluster(vectors, k)):
        groups.setdefault(g, []).append(e)
    kept = sorted((g for g in groups.values() if len({e["doc_id"] for e in g}) >= 2), key=len, reverse=True)
    if not kept:
        return []
    block = "\n\n".join(f"Group {n}:\n{_items(g)}" for n, g in enumerate(kept, start=1))
    raw = _ask(_NAME.format(note=DATA_NOTE, groups=block), "verify", allow_cloud)
    listed = [t for t in raw.get("themes", []) if isinstance(t, dict)] if isinstance(raw.get("themes"), list) else []
    named = {_group_no(t.get("group")): t for t in listed}
    if None in named and len(listed) == len(kept):  # no usable group numbers: the reply follows the group order
        named = dict(enumerate(listed, start=1))
    out = []
    for n, g in enumerate(kept, start=1):
        t = named.get(n, {})
        ids = {e["evidence_id"] for e in g}
        summary, _ = strip_invalid(_bracket_ids(str(t.get("summary") or "").strip()), ids)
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
    # A source is excluded either for meeting an exclusion criterion or for failing an inclusion criterion. Accepting
    # only exclusion criteria pushed models to name one that didn't fit (a retrieval paper excluded as "security").
    known = [c.strip().lower() for c in exclusion + inclusion if c.strip()]
    named = crit and any(c in crit.lower() or crit.lower() in c for c in known)  # copied, maybe trimmed
    if decision != "unsure" and (eid is None or (decision == "exclude" and not named)):
        decision, reason = "unsure", f"Needs your decision: the model's answer couldn't be checked ({reason or 'no reason'})."
    return {"decision": decision, "criterion": crit if decision != "unsure" else "", "reason": reason, "evidence_id": eid}
