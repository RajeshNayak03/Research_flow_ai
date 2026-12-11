"""Turn ai_engine results into the API's citation shape: [E#] markers become [1], [2]… in order of use."""
import re

SYSTEM_NO_SOURCES = """You are ResearchFlow, a careful research assistant.
No documents were searched for this question, so answer from general knowledge, say you have no sources for it,
and keep uncertain points clearly marked. Do not invent citations, papers, URLs or page numbers."""

_CITE = re.compile(r"\[(E\d+(?:\s*,\s*E\d+)*)\]")


def passage(e: dict) -> dict:
    return {"evidence_id": e["evidence_id"], "document_id": e["doc_id"], "filename": e["title"], "page": e["page"],
            "passage": e["text"], "char_start": e.get("char_start"), "char_end": e.get("char_end"),
            "score": e.get("score"), "ocr_confidence": e.get("ocr_confidence")}


def renumber(answer: str, citations: list[dict], also: list[str] = ()) -> tuple[str, list[dict]]:
    """[E3, E1] -> [1][2]; returns the new text and numbered citations: the ones the answer uses, then the ids in
    `also` (passages cited outside the answer text, such as contradictions or fact-check evidence)."""
    by_id = {c["evidence_id"]: c for c in citations}
    order: list[str] = []

    def fix(m):
        out = []
        for i in (x.strip() for x in m.group(1).split(",")):
            if i in by_id:
                if i not in order:
                    order.append(i)
                out.append(f"[{order.index(i) + 1}]")
        return "".join(out)

    text = _CITE.sub(fix, answer)
    order += [i for i in dict.fromkeys(also) if i in by_id and i not in order]
    return text, [{"n": n, **passage(by_id[i])} for n, i in enumerate(order, start=1)]


def number_claim(text: str, ids: dict[str, int]) -> str:
    """Rewrite a claim's [E#] markers with the answer's numbers, so a claim and the answer cite the same [n]."""
    return _CITE.sub(lambda m: "".join(f"[{ids[i]}]" for i in (x.strip() for x in m.group(1).split(",")) if i in ids), text)
