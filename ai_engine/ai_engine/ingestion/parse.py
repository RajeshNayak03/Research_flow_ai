"""Turn an uploaded file into pages of text, keeping 1-based page numbers for citations.

PDFs (workflow §5, "Scanned or complex layout? -> OCR or layout-aware extraction"):
- a page with no text layer but an image is read with Tesseract OCR, and its mean word confidence is kept so
  citations from it can be flagged as uncertain;
- two-column pages are read column by column instead of across;
- tables found by PyMuPDF are written as Markdown rows in place of their loose cell text;
- figures, tables and numbered equations are kept as page regions (box in PDF points, label, caption), so the
  viewer can show the original image of the region a citation points at (workflow §5, §11 Multimodal).
"""
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

MAX_BYTES = 50 * 1024 * 1024  # matches the upload limit in the requirements
# Source code and config for technical research (workflow §11): read as text, chunked at definitions.
CODE_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs", ".c", ".h", ".cpp", ".hpp", ".cs", ".rb",
            ".php", ".kt", ".swift", ".scala", ".sql", ".sh", ".json", ".yaml", ".yml", ".toml", ".ipynb"}
OCR_LANG = os.getenv("RF_OCR_LANG", "eng")  # Tesseract language codes, e.g. "eng+deu"
OCR_DPI = 300
OCR_MIN_CHARS = 20  # a page with less text than this and an image on it is treated as scanned
LOW_OCR_CONFIDENCE = 80.0  # mean word confidence (0-100) below which OCR text is flagged as uncertain


class IngestError(Exception):
    """A user-facing reason the file could not be ingested."""


@dataclass
class Page:
    number: int  # 1-based, as printed in the citation
    text: str
    ocr_confidence: float | None = None  # mean Tesseract word confidence 0-100; None = text layer, not OCR
    regions: list[dict] = field(default_factory=list)  # {kind: figure|table|equation, label, caption, bbox}


def parse(path: str | Path) -> list[Page]:
    path = Path(path)
    if not path.is_file():
        raise IngestError(f"File not found: {path.name}")
    if path.stat().st_size > MAX_BYTES:
        raise IngestError("File is larger than 50 MB.")
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        pages = _parse_pdf(path)
    elif suffix == ".docx":
        pages = _parse_docx(path)
    elif suffix in (".txt", ".md") or suffix in CODE_EXT:
        # Plain text has no pages; treat the whole file as page 1.
        pages = [Page(1, path.read_text(encoding="utf-8", errors="replace"))]
    else:
        raise IngestError(f"Unsupported file type: {suffix or 'none'}. Use PDF, DOCX, TXT, MD or a source code file.")
    pages = [p for p in pages if p.text.strip()]
    if not pages:
        raise IngestError("No extractable text. The file is empty, or a scanned image OCR could not read.")
    return pages


def _parse_pdf(path: Path) -> list[Page]:
    import pymupdf as fitz

    try:
        doc = fitz.open(path)
    except Exception as e:  # corrupt or not really a PDF
        raise IngestError(f"Could not open PDF: {e}") from e
    with doc:
        if doc.needs_pass:
            raise IngestError("PDF is password protected.")
        out = []
        for i, page in enumerate(doc):
            text = _layout_text(page)
            if len(text.strip()) < OCR_MIN_CHARS and page.get_images():
                text, conf = _ocr(page)
                out.append(Page(i + 1, text, round(conf, 1)))
            else:
                out.append(Page(i + 1, text, regions=_regions(page)))
        return out


def _layout_text(page) -> str:
    """Page text in reading order, with tables as Markdown. Single-column pages keep PyMuPDF's block order."""
    blocks = _blocks(page)
    tables = []
    try:
        tables = [(t.bbox, t.to_markdown().strip()) for t in page.find_tables().tables]
    except Exception:  # table detection is best effort; the plain text is still there
        pass
    for n, (bbox, md) in enumerate(tables, start=1):
        x0, y0, x1, y1 = bbox
        inside = lambda b: x0 <= (b[0] + b[2]) / 2 <= x1 and y0 <= (b[1] + b[3]) / 2 <= y1  # noqa: E731
        first = next((i for i, b in enumerate(blocks) if inside(b)), len(blocks))
        blocks = [b for b in blocks if not inside(b)]
        blocks.insert(min(first, len(blocks)), (x0, y0, x1, y1, f"[Table {n}]\n{md}"))
    return "\n\n".join(b[4] for b in _reading_order(blocks, page.rect.width))


_CAPTION = re.compile(r"^\s*(fig(?:ure)?\.?|table)\s*(\d+)", re.I)
_EQ_NUM = re.compile(r"\((\d{1,3}[a-z]?)\)\s*$")
_MATH = set("=+−-×·∑∏∫√≤≥≈≠∈∀∂∇^_/()[]{}|αβγδεθλμσφψωΣΠΩ")
MIN_FIGURE_SHARE = 0.02  # a figure must cover at least this share of the page, to skip logos and rules


def _regions(page) -> list[dict]:
    """Figures (images and vector drawings), tables and numbered equations, each with its caption when one is next
    to it. Best effort: a region that isn't found still has its text in the page, so nothing is lost."""
    import pymupdf as fitz

    area = page.rect.width * page.rect.height
    blocks = _blocks(page)
    captions = [(b, m) for b in blocks if (m := _CAPTION.match(b[4]))]
    try:
        tables = [fitz.Rect(t.bbox) for t in page.find_tables().tables]
    except Exception:
        tables = []
    boxes = [fitz.Rect(b["bbox"]) for b in page.get_text("dict")["blocks"] if b["type"] == 1]
    try:
        boxes += [r for r in page.cluster_drawings() if not any(r.intersects(t) for t in tables)]
    except Exception:  # older PyMuPDF: images only
        pass
    figures = []
    for r in sorted(boxes, key=lambda r: -r.get_area()):
        if r.get_area() >= MIN_FIGURE_SHARE * area and not any(r.intersects(f) for f in figures):
            figures.append(r)

    def caption(r, word: str) -> tuple[str, str]:
        """Nearest "Figure n"/"Table n" block that overlaps the region horizontally, within 80 pt above or below."""
        best = None
        for b, m in captions:
            if m.group(1).lower().startswith("fig") != (word == "Figure") or b[2] < r.x0 or b[0] > r.x1:
                continue
            gap = b[1] - r.y1 if b[1] >= r.y1 - 2 else r.y0 - b[3]
            if -2 <= gap <= 80 and (best is None or gap < best[0]):
                best = (gap, b, m)
        if not best:
            return "", ""
        _, b, m = best
        return f"{word} {m.group(2)}", " ".join(b[4].split())[:500]

    out = []
    for kind, word, rects in (("figure", "Figure", figures), ("table", "Table", tables)):
        for r in rects:
            label, cap = caption(r, word)
            out.append({"kind": kind, "label": label, "caption": cap, "bbox": [round(v, 1) for v in r]})
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            text = "".join(s["text"] for s in ln["spans"]).strip()
            m = _EQ_NUM.search(text)
            body = text[:m.start()] if m else ""
            if m and "=" in body and sum(c in _MATH for c in body) >= 3:
                x0, y0, x1, y1 = ln["bbox"]
                out.append({"kind": "equation", "label": f"Equation ({m.group(1)})", "caption": " ".join(body.split()),
                            "bbox": [round(v, 1) for v in (x0, y0 - 4, x1, y1 + 4)]})
    return out


def _blocks(page) -> list[tuple]:
    """Text blocks (x0, y0, x1, y1, text). MuPDF can join lines of both columns that share a baseline into one
    block; such a block is split back into its left and right lines."""
    mid, out = page.rect.width / 2, []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        lines = [(ln["bbox"], "".join(s["text"] for s in ln["spans"])) for ln in b["lines"]]
        lines = [(bb, t) for bb, t in lines if t.strip()]
        sides = [[ln for ln in lines if ln[0][2] <= mid], [ln for ln in lines if ln[0][0] >= mid]]
        groups = sides if all(sides) and len(sides[0]) + len(sides[1]) == len(lines) else [lines]
        for g in groups:
            if g:
                out.append((min(bb[0] for bb, _ in g), min(bb[1] for bb, _ in g), max(bb[2] for bb, _ in g),
                            max(bb[3] for bb, _ in g), "\n".join(t.strip() for _, t in g)))
    return out


def _reading_order(blocks: list[tuple], width: float) -> list[tuple]:
    """Two-column pages: read the left column, then the right, between full-width blocks (titles, figures)."""
    mid = width / 2
    left = [b for b in blocks if b[2] <= mid + 5]
    right = [b for b in blocks if b[0] >= mid - 5]
    if len(left) < 2 or len(right) < 2:
        return blocks  # not two columns: the PDF's own order is usually right
    out, band = [], []
    for b in sorted(blocks, key=lambda b: (b[1], b[0])):
        if b[0] < mid - 5 and b[2] > mid + 5:  # spans both columns: finish the columns above it first
            out += sorted(band, key=lambda b: ((b[0] + b[2]) / 2 >= mid, b[1]))
            out.append(b)
            band = []
        else:
            band.append(b)
    return out + sorted(band, key=lambda b: ((b[0] + b[2]) / 2 >= mid, b[1]))


def _ocr(page) -> tuple[str, float]:
    """Tesseract OCR of one rendered page: (text, mean word confidence 0-100)."""
    missing = IngestError("This PDF is a scanned image. Install Tesseract OCR (see ai_engine/README.md) to read it.")
    try:
        import pytesseract
        from PIL import Image
    except ImportError as e:
        raise missing from e
    if cmd := os.getenv("TESSERACT_CMD"):  # Windows: the installer doesn't put tesseract.exe on PATH
        pytesseract.pytesseract.tesseract_cmd = cmd
    pix = page.get_pixmap(dpi=OCR_DPI)
    img = Image.frombytes("RGB" if pix.n < 4 else "RGBA", (pix.width, pix.height), pix.samples)
    try:
        data = pytesseract.image_to_data(img, lang=OCR_LANG, output_type=pytesseract.Output.DICT, timeout=120)
    except pytesseract.TesseractNotFoundError as e:
        raise missing from e
    except pytesseract.TesseractError as e:  # e.g. a language pack that isn't installed
        raise IngestError(f"OCR failed on page {page.number + 1}: {e.message}") from e
    except RuntimeError as e:  # pytesseract's timeout (TesseractError is a RuntimeError too, so it goes first)
        raise IngestError(f"OCR timed out on page {page.number + 1}.") from e
    lines: dict[tuple, list[str]] = {}
    confs = []
    for word, conf, *key in zip(data["text"], data["conf"], data["block_num"], data["par_num"], data["line_num"]):
        if word.strip() and float(conf) >= 0:
            lines.setdefault(tuple(key), []).append(word)
            confs.append(float(conf))
    text, prev = [], None
    for key, words in lines.items():  # Tesseract returns words in reading order
        if prev is not None and key[:2] != prev[:2]:
            text.append("")  # blank line between paragraphs
        text.append(" ".join(words))
        prev = key
    return "\n".join(text), (sum(confs) / len(confs) if confs else 0.0)


def _parse_docx(path: Path) -> list[Page]:
    import docx  # python-docx
    from docx.oxml.ns import qn
    from docx.table import Table

    try:
        d = docx.Document(str(path))
    except Exception as e:
        raise IngestError(f"Could not open DOCX: {e}") from e
    # DOCX has no fixed pages. Pages are split at explicit page breaks and at the breaks Word saved from its
    # last layout (w:lastRenderedPageBreak), so numbers match Word's when the file was saved by Word.
    # shortcut: files from other editors carry only explicit breaks, so their later page numbers can run low.
    pages, cur = [], []

    def new_page():
        nonlocal cur
        if "".join(cur).strip():  # consecutive breaks (explicit + rendered at the same spot) count once
            pages.append("".join(cur))
            cur = []

    for el in d.element.body.iterchildren():
        if el.tag == qn("w:p"):
            for node in el.iter(qn("w:t"), qn("w:br"), qn("w:lastRenderedPageBreak"), qn("w:tab")):
                if node.tag == qn("w:t"):
                    cur.append(node.text or "")
                elif node.tag == qn("w:tab"):
                    cur.append("\t")
                elif node.tag == qn("w:lastRenderedPageBreak") or node.get(qn("w:type")) == "page":
                    new_page()
            cur.append("\n")
        elif el.tag == qn("w:tbl"):
            cur += [" | ".join(c.text for c in row.cells) + "\n" for row in Table(el, d._body).rows]
    pages.append("".join(cur))
    return [Page(i + 1, t) for i, t in enumerate(pages)]
