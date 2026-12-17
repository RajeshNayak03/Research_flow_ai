"""Source credibility and independence for research reports (workflow §8, §20, Appendix: evidence objects).

Credibility is the workflow's illustrative heuristic: authority 25%, relevance 25%, methodology 25%, freshness 10%,
independent corroboration 15%. It is not a probability that a source is right, and the report says so.
Independence groups citations that are the same original: same DOI, same title, or passages that repeat the
same text. A claim backed only by one group counts as one source, however many copies cite it."""
import math
import re
from datetime import datetime, timezone

WEIGHTS = {"authority": 0.25, "relevance": 0.25, "methodology": 0.25, "freshness": 0.10, "corroboration": 0.15}
_METHOD = re.compile(r"\b(randomi[sz]ed|participants|sample size|n\s*=\s*\d|cohort|we (?:measured|evaluated|trained|tested)|"
                     r"experiment|dataset|benchmark|control group|statistically significant|p\s*[<=]\s*0?\.\d|"
                     r"confidence interval|baseline|ablation|survey of \d+)", re.I)
_WORD = re.compile(r"[a-z0-9]+")
COPY_JACCARD = 0.5  # share of 5-word shingles two passages must have in common to count as the same text


def combine(parts: dict[str, float]) -> int:
    """Workflow §20 example: 85, 90, 75, 80, 70 -> 81."""
    return round(sum(WEIGHTS[k] * parts[k] for k in WEIGHTS))


def _authority(doc) -> float:
    src, upd = doc.source or {}, (doc.integrity or {}).get("updates", [])
    if any(u.get("kind") == "retraction" for u in upd):
        return 0
    if any(u.get("kind") == "concern" for u in upd):
        return 30
    if doc.kind == "paper":
        return 85 if src.get("peer_reviewed") else 60 if src.get("is_preprint") else 70
    if doc.kind == "web":
        return 45
    return 60  # the user's own upload: we can't judge it, so neither trusted nor distrusted


def _freshness(doc, year_now: int) -> float:
    year = (doc.source or {}).get("year")
    if not isinstance(year, int):
        return 50
    return max(30, min(100, 100 - 10 * max(0, year_now - year - 2)))


def _relevance(score) -> float:
    # Reranker logits (or a small fusion score, which lands near 50): squash to 0-100.
    return 50 if score is None else round(100 / (1 + math.exp(-float(score))))


def _shingles(text: str) -> set[tuple]:
    w = _WORD.findall(text.lower())
    return {tuple(w[i:i + 5]) for i in range(max(0, len(w) - 4))}


def _norm_title(t: str) -> str:
    return " ".join(_WORD.findall(re.sub(r"\.(pdf|docx?|txt|pptx)$", "", (t or "").lower())))


def groups(cites: list[dict], docs: dict) -> dict[int, int]:
    """citation n -> group id; citations in one group come from the same original (same document, DOI or title,
    or copied text across documents)."""
    parent = {c["n"]: c["n"] for c in cites}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def join(a, b):
        parent[find(a)] = find(b)

    keys: dict[tuple, int] = {}
    for c in cites:
        d = docs.get(c["document_id"])
        src = (d.source or {}) if d else {}
        for k in (("doc", c["document_id"]), ("doi", (src.get("doi") or "").lower()), ("title", _norm_title(c["filename"]))):
            if k[1]:
                if k in keys:
                    join(c["n"], keys[k])
                keys.setdefault(k, c["n"])
    sh = {c["n"]: _shingles(c["passage"]) for c in cites}
    for i, a in enumerate(cites):
        for b in cites[i + 1:]:
            x, y = sh[a["n"]], sh[b["n"]]
            if x and y and find(a["n"]) != find(b["n"]) and len(x & y) / len(x | y) >= COPY_JACCARD:
                join(a["n"], b["n"])
    return {n: find(n) for n in parent}


def _supporting(claim: dict) -> list[int]:
    st = {s["citation"]: s["stance"] for s in claim.get("stances", [])}
    return [n for n in claim.get("citations", []) if st.get(n, "supports") == "supports"]


def assess(cites: list[dict], claims: list[dict], docs: dict, year_now: int | None = None) -> list[str]:
    """Adds `credibility` {score, parts} and `group` to each citation and `independent_sources` to each claim, in
    place. Returns report limitations for claims whose support is one original repeated."""
    year_now = year_now or datetime.now(timezone.utc).year
    g = groups(cites, docs)
    # corroboration: how many other independent groups back the same claims this citation backs
    others: dict[int, set] = {c["n"]: set() for c in cites}
    notes = []
    for i, cl in enumerate(claims, start=1):
        sup = [n for n in _supporting(cl) if n in g]
        ind = {g[n] for n in sup}
        cl["independent_sources"] = len(ind)
        for n in sup:
            others[n] |= ind - {g[n]}
        if len(sup) > 1 and len(ind) == 1:
            notes.append(f"Claim {i} cites {len(sup)} passages, but they repeat one original source, so it counts as one: "
                         + cl["text"][:160])
    for c in cites:
        d = docs.get(c["document_id"])
        if d is None:
            continue
        parts = {"authority": _authority(d), "relevance": _relevance(c.get("score")),
                 "methodology": 75 if _METHOD.search(c["passage"]) else 50,
                 "freshness": _freshness(d, year_now),
                 "corroboration": (40, 70, 100)[min(2, len(others[c["n"]]))]}
        c["credibility"] = {"score": combine(parts), "parts": parts}
        c["group"] = g[c["n"]]
    return notes


# ---------- report editing (workflow §15: "Report editor preserves versions and revalidates edited claims") ----------
KEPT = ("supported", "partial", "contradicted", "unverified", "edited")
_DERIVED = ("Removed, could not be verified", "Not independently verified", "Edited by you", "Claim ")
_N = re.compile(r"\[(\d+)\]")


def cited_numbers(text: str, valid: set[int]) -> list[int]:
    """[n] markers in an edited claim that point at one of the report's citations (others are dropped)."""
    return list(dict.fromkeys(n for n in map(int, _N.findall(text)) if n in valid))


def clean(text: str, valid: set[int]) -> str:
    """Remove [n] markers that point at no citation of this report: an edit may not invent a source."""
    return _N.sub(lambda m: m.group(0) if int(m.group(1)) in valid else "", text).strip()


def refresh(result: dict, docs: dict) -> dict:
    """Rebuild what depends on the claims after an edit or a re-check: answer, status, limitations, credibility."""
    claims, cites = result["claims"], result["citations"]
    result["answer"] = " ".join(c["text"] for c in claims if c["verdict"] in KEPT)
    edited = [c for c in claims if c["verdict"] == "edited"]
    stopped = any(l.startswith("Stopped early") for l in result.get("limitations", []))
    weak = edited or any(c["verdict"] in ("unsupported", "unverified") for c in claims)
    if result.get("status") in ("completed", "partial"):
        result["status"] = "partial" if weak or stopped else "completed"
    base = [l for l in result.get("limitations", []) if not l.startswith(_DERIVED)]
    result["limitations"] = base \
        + [f"Removed, could not be verified ({c['reason']}): {c['text']}" for c in claims if c["verdict"] == "unsupported"] \
        + [f"Not independently verified: {c['text']}" for c in claims if c["verdict"] == "unverified"] \
        + ([f"Edited by you and not checked again yet: {len(edited)} claim(s). Re-check them before relying on the report."]
           if edited else []) \
        + assess(cites, claims, docs)
    return result
