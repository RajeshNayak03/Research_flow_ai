"""Split pages into overlapping chunks that never cross a page, so every chunk cites one page."""
import re
from dataclasses import dataclass

from .. import config
from .parse import Page

_WORD = re.compile(r"\S+")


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
