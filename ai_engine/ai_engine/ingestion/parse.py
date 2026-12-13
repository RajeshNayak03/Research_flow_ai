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
    elif suffix == ".pptx":
        pages = _parse_pptx(path)
    elif suffix in (".txt", ".md") or suffix in CODE_EXT:
        # Plain text has no pages; treat the whole file as page 1.
        pages = [Page(1, path.read_text(encoding="utf-8", errors="replace"))]
    else:
        raise IngestError(f"Unsupported file type: {suffix or 'none'}. Use PDF, DOCX, PPTX, TXT, MD or a source code file.")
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


_CAPTION = re.compile(r"^\s*(fig(?:ure)?\.?|table)\s*(\d+)\s*[:.|]", re.I)  # "Figure 2:", not "Figure 2 shows"
_EQ_NUM = re.compile(r"\((\d{1,3}[a-z]?)\)\s*$")
_MATH = set("=+−-×·∑∏∫√≤≥≈≠∈∀∂∇^_/()[]{}|αβγδεθλμσφψωΣΠΩ")
MIN_FIGURE_SHARE = 0.02  # an uncaptioned figure must cover at least this share of the page, to skip logos and rules


def _lines(page) -> list[dict]:
    """Text lines with their words, so prose (long lines of closely spaced words) can be told from figure labels
    and table rows."""
    lines: dict[tuple, dict] = {}
    for x0, y0, x1, y1, w, b, ln, _ in page.get_text("words"):
        d = lines.setdefault((b, ln), {"words": [], "block": b, "first": ln == 0})
        d["words"].append((x0, y0, x1, y1, w))
    out = []
    for d in lines.values():
        ws = sorted(d["words"])
        h = max(w[3] - w[1] for w in ws)
        gap = max((b[0] - a[2] for a, b in zip(ws, ws[1:])), default=0)
        out.append({"bbox": (min(w[0] for w in ws), min(w[1] for w in ws), max(w[2] for w in ws), max(w[3] for w in ws)),
                    "text": " ".join(w[4] for w in ws), "block": d["block"], "first": d["first"], "dense": len(ws) >= 5 and gap < 1.5 * h})
    return sorted(out, key=lambda d: (d["bbox"][1], d["bbox"][0]))


def _regions(page) -> list[dict]:
    """Figures, tables and numbered equations. Detection starts from the "Figure n:" / "Table n:" captions: a
    figure is what lies between its caption and the nearest prose above it (or below, when nothing is above), a
    table the same but below first, both within the caption's column. Graphics no caption claims become unlabelled
    figures. Best effort: a region that isn't found still has its text in the page, so nothing is lost."""
    import pymupdf as fitz

    W, H = page.rect.width, page.rect.height
    lines = [ln for ln in _lines(page) if not ln["text"].strip().isdigit()]  # drop page numbers
    mid = W / 2
    dense = [ln for ln in lines if ln["dense"]]
    halves = [ln for ln in dense if ln["bbox"][2] < mid + 10 or ln["bbox"][0] > mid - 10]
    two_col = len(dense) >= 6 and len(halves) >= 0.7 * len(dense)
    xs = [ln["bbox"][0] for ln in dense] or [0]
    xe = [ln["bbox"][2] for ln in dense] or [W]
    full = (min(xs), max(max(xe), W - min(xs)))  # margins are symmetric even when one column is short

    def column(x0, x1):
        if not two_col or (x0 < mid - 10 and x1 > mid + 10):
            return full
        return (full[0], mid) if x1 <= mid + 10 else (mid, full[1])

    def prose(ln):  # a line of running text: closely spaced words across most of its own column
        col = column(ln["bbox"][0], ln["bbox"][2])
        return (ln["dense"] and ln["bbox"][0] <= col[0] + 15  # starts at the margin (or a paragraph indent)
                and ln["bbox"][2] - ln["bbox"][0] >= 0.6 * (col[1] - col[0]))

    graphics = [fitz.Rect(b["bbox"]) for b in page.get_text("dict")["blocks"] if b["type"] == 1]
    graphics += [fitz.Rect(d["rect"]) for d in page.get_drawings() if d["rect"].width < W * 0.98]
    caps, seen = [], set()
    for ln in lines:
        # a caption opens its own block; "Table 6. We ..." wrapped inside a paragraph is a mention, not a caption
        if ln["first"] and (m := _CAPTION.match(ln["text"])) and ln["block"] not in seen:
            seen.add(ln["block"])
            cap = [c for c in lines if c["block"] == ln["block"]]
            box = fitz.Rect(*cap[0]["bbox"])
            for c in cap[1:]:
                box |= c["bbox"]
            caps.append((m, box, " ".join(c["text"] for c in cap)))
    cap_blocks = seen

    def grow(box, col, up: bool):
        """Text lines and graphics in the column from the caption to the nearest prose or other caption."""
        inside = lambda r: r[0] >= col[0] - 6 and r[2] <= col[1] + 6
        touches = lambda r: r[2] > col[0] and r[0] < col[1]  # prose in either column stops a full-width region
        if up:
            stops = [ln["bbox"][3] for ln in lines if touches(ln["bbox"]) and ln["bbox"][3] <= box.y0 + 1
                     and (prose(ln) or ln["block"] in cap_blocks)]
            lo, hi = max(stops, default=0), box.y0
        else:
            stops = [ln["bbox"][1] for ln in lines if touches(ln["bbox"]) and ln["bbox"][1] >= box.y1 - 1
                     and (prose(ln) or ln["block"] in cap_blocks)]
            lo, hi = box.y1, min(stops, default=H)
        within = lambda r: inside(r) and r[1] >= lo - 1 and r[3] <= hi + 1
        texts = [fitz.Rect(ln["bbox"]) for ln in lines if within(ln["bbox"]) and ln["block"] not in cap_blocks]
        art = [g for g in graphics if within(g)]
        return texts, art

    def union(rects):  # by hand: PyMuPDF skips empty rects, and a table rule or an arrow is one
        return fitz.Rect(min(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects), max(r[3] for r in rects))

    out, taken = [], []
    for m, box, text in caps:
        is_fig = m.group(1).lower().startswith("fig")
        col = column(box.x0, box.x1)
        for _, nb, _ in caps:  # side-by-side tables or figures: each gets the part of the column on its side
            if nb is not box and abs(nb.y0 - box.y0) < 15:
                if nb.x1 <= box.x0:
                    col = (max(col[0], (nb.x1 + box.x0) / 2), col[1])
                elif nb.x0 >= box.x1:
                    col = (col[0], min(col[1], (box.x1 + nb.x0) / 2))
        found = None
        for up in ((True, False) if is_fig else (False, True)):
            texts, art = grow(box, col, up)
            if art and is_fig:  # keep only the labels on or next to the drawing, not a heading above it
                r = union(art)
                texts = [t for t in texts if t.intersects(r + (-15, -15, 15, 15))]
            if (is_fig and (art or len(texts) >= 3)) or (not is_fig and len(texts) >= 2):
                found = union(texts + art)
                break
        if found is None:
            continue
        taken.append(found)
        out.append({"kind": "figure" if is_fig else "table", "label": f"{'Figure' if is_fig else 'Table'} {m.group(2)}",
                    "caption": " ".join(text.split())[:500], "bbox": [round(v, 1) for v in found]})
    try:
        loose = list(page.cluster_drawings())
    except Exception:  # older PyMuPDF: images only
        loose = []
    loose += [g for g in graphics if g.get_area() >= MIN_FIGURE_SHARE * W * H]
    for r in sorted(loose, key=lambda r: -r.get_area()):
        if r.get_area() >= MIN_FIGURE_SHARE * W * H and not any(r.intersects(t) for t in taken):
            taken.append(r)
            out.append({"kind": "figure", "label": "", "caption": "", "bbox": [round(v, 1) for v in r]})
    out += _equations(lines, column, prose)
    return out


def _equations(lines, column, prose) -> list[dict]:
    """Numbered display equations: "(n)" at the end of a line of math, or alone on its line (as LaTeX sets it)
    with the math to its left. Each line of display math (indented, not prose) goes to the nearest number."""
    mid = lambda b: (b[1] + b[3]) / 2
    nums = [ln for ln in lines if _EQ_NUM.fullmatch(ln["text"].strip())]
    parts: dict[int, list] = {id(n): [] for n in nums}
    for o in lines:
        col = column(o["bbox"][0], o["bbox"][2])
        near = [n for n in nums if n is not o and o["bbox"][2] <= n["bbox"][0] and abs(mid(o["bbox"]) - mid(n["bbox"])) < 14
                and o["bbox"][0] > col[0] + 12 and column(*n["bbox"][::2]) == col]
        if near and not prose(o):
            parts[id(min(near, key=lambda n: abs(mid(o["bbox"]) - mid(n["bbox"]))))].append(o)
    out, seen = [], set()
    for ln in lines:
        m = _EQ_NUM.search(ln["text"])
        if not m:
            continue
        if m.start() > 0:  # number on the same line as the math
            body, box = [ln["text"][:m.start()]], [ln["bbox"]]
        else:
            band = parts.get(id(ln), [])
            body, box = [o["text"] for o in band], [o["bbox"] for o in band] + [ln["bbox"]]
        math = " ".join(body)
        n_math = sum(c in _MATH for c in math)
        if not ("=" in math and n_math >= 2 or n_math >= 4) or m.group(1) in seen:
            continue
        seen.add(m.group(1))
        bx = (min(b[0] for b in box), min(b[1] for b in box) - 4, max(b[2] for b in box), max(b[3] for b in box) + 4)
        out.append({"kind": "equation", "label": f"Equation ({m.group(1)})", "caption": " ".join(math.split()),
                    "bbox": [round(v, 1) for v in bx]})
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


def _parse_pptx(path: Path) -> list[Page]:
    """One page per slide, so a citation says "slide 4" as page 4: text boxes in reading order, table rows as
    "a | b" lines, then the speaker notes."""
    from pptx import Presentation

    try:
        deck = Presentation(str(path))
    except Exception as e:
        raise IngestError(f"Could not open PPTX: {e}") from e

    def lines(shapes):
        for sh in sorted(shapes, key=lambda s: (s.top or 0, s.left or 0)):
            if sh.shape_type == 6:  # group: recurse into its shapes
                yield from lines(sh.shapes)
            elif sh.has_text_frame and sh.text_frame.text.strip():
                yield sh.text_frame.text
            elif getattr(sh, "has_table", False) and sh.has_table:
                yield from (" | ".join(c.text for c in row.cells) for row in sh.table.rows)

    pages = []
    for i, slide in enumerate(deck.slides, 1):
        text = "\n".join(lines(slide.shapes))
        if slide.has_notes_slide and (notes := slide.notes_slide.notes_text_frame.text.strip()):
            text += "\n\nSpeaker notes: " + notes
        pages.append(Page(i, text))
    return pages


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
