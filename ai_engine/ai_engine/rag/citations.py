"""Deterministic citation handling: label evidence, validate [E#] markers, split claims."""
import re

_CITE = re.compile(r"\[(E\d+(?:\s*,\s*E\d+)*)\]")
_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"(])")


def label(passages: list[dict]) -> list[dict]:
    """Give each passage a stable evidence id E1..En for this answer."""
    return [dict(p, evidence_id=f"E{i}") for i, p in enumerate(passages, start=1)]


def context_block(evidence: list[dict]) -> str:
    return "\n\n".join(f"[{e['evidence_id']}] ({e['title']}, p. {e['page']})\n{e['text']}" for e in evidence)


def cited_ids(text: str) -> list[str]:
    return [i.strip() for m in _CITE.finditer(text) for i in m.group(1).split(",")]


def strip_invalid(text: str, valid: set[str]) -> tuple[str, list[str]]:
    """Remove citation markers that point at no retrieved passage. Never keep a made-up citation."""
    invalid = []

    def fix(m):
        ids = [i.strip() for i in m.group(1).split(",")]
        bad = [i for i in ids if i not in valid]
        invalid.extend(bad)
        good = [i for i in ids if i in valid]
        return f"[{', '.join(good)}]" if good else ""

    return _CITE.sub(fix, text), invalid


def claims(text: str) -> list[dict]:
    """Split an answer into sentence-level claims with the evidence ids each one cites."""
    out = []
    for para in text.split("\n"):
        for s in _SENT.split(para.strip()):
            if s.strip():
                out.append({"text": s.strip(), "evidence_ids": cited_ids(s)})
    return out


def citation_list(answer: str, evidence: list[dict]) -> list[dict]:
    used = set(cited_ids(answer))
    keep = ("evidence_id", "doc_id", "title", "page", "text", "char_start", "char_end", "score", "ocr_confidence")
    return [{k: e.get(k) for k in keep} for e in evidence if e["evidence_id"] in used]
