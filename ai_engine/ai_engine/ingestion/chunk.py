"""Split pages into overlapping chunks that never cross a page, so every chunk cites one page."""
import re
from dataclasses import dataclass

from .. import config
from .parse import Page

_WORD = re.compile(r"\S+")
# A line that starts a top-level definition in common languages: a natural place to cut code.
_DEF = re.compile(r"^(?:@|(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:def|class|function|func|fn|impl|struct|enum|trait|"
                  r"interface|type|module|package|public|private|protected|static|const|let|var|CREATE|SELECT)\b)", re.M)


@dataclass
class Chunk:
    page: int
    text: str
    char_start: int  # offsets into the page text, for highlighting the exact passage
    char_end: int
    ocr_confidence: float | None = None  # from the page; set when its text came from OCR


def chunk_pages(pages: list[Page], size: int = config.CHUNK_TOKENS,
                overlap: int = config.CHUNK_OVERLAP) -> list[Chunk]:
    # shortcut: words approximate tokens (~0.75 words/token for English); swap in the
    # embedding model's tokenizer if chunk-size experiments need exact counts.
    assert 0 <= overlap < size
    chunks = []
    for page in pages:
        words = list(_WORD.finditer(page.text))
        start = 0
        while start < len(words):
            end = min(start + size, len(words))
            a, b = words[start].start(), words[end - 1].end()
            chunks.append(Chunk(page.number, page.text[a:b], a, b, page.ocr_confidence))
            if end == len(words):
                break
            start = end - overlap
    return chunks


def chunk_code(pages: list[Page], size: int = config.CHUNK_TOKENS) -> list[Chunk]:
    """Code-aware chunks (workflow §5, §11): cut only before a top-level definition, so a function stays whole.
    Definitions are packed together up to `size` words; one longer than that is split by words like prose."""
    chunks = []
    for page in pages:
        starts = sorted({0, *(m.start() for m in _DEF.finditer(page.text))})
        pieces = [(a, b) for a, b in zip(starts, [*starts[1:], len(page.text)]) if page.text[a:b].strip()]
        group: list[tuple[int, int]] = []

        def flush():
            if group:
                a, b = group[0][0], group[-1][1]
                b = a + len(page.text[a:b].rstrip())
                chunks.append(Chunk(page.number, page.text[a:b], a, b))
                group.clear()

        for a, b in pieces:
            words = len(_WORD.findall(page.text[a:b]))
            if words > size:
                flush()
                for c in chunk_pages([Page(page.number, page.text[a:b])], size):
                    chunks.append(Chunk(page.number, c.text, a + c.char_start, a + c.char_end))
                continue
            if group and len(_WORD.findall(page.text[group[0][0]:b])) > size:
                flush()
            group.append((a, b))
        flush()
    return chunks
