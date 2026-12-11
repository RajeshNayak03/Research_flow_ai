"""Turn an uploaded file into pages of text, keeping 1-based page numbers for citations."""
from dataclasses import dataclass
from pathlib import Path

MAX_BYTES = 50 * 1024 * 1024  # matches the upload limit in the requirements
# Source code and config for technical research (workflow §11): read as text, chunked at definitions.
CODE_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs", ".c", ".h", ".cpp", ".hpp", ".cs", ".rb",
            ".php", ".kt", ".swift", ".scala", ".sql", ".sh", ".json", ".yaml", ".yml", ".toml", ".ipynb"}


class IngestError(Exception):
    """A user-facing reason the file could not be ingested."""


@dataclass
class Page:
    number: int  # 1-based, as printed in the citation
    text: str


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
        pages = [Page(1, _parse_docx(path))]
    elif suffix in (".txt", ".md") or suffix in CODE_EXT:
        # Plain text has no pages; treat the whole file as page 1.
        pages = [Page(1, path.read_text(encoding="utf-8", errors="replace"))]
    else:
        raise IngestError(f"Unsupported file type: {suffix or 'none'}. Use PDF, DOCX, TXT, MD or a source code file.")
    pages = [p for p in pages if p.text.strip()]
    if not pages:
        # shortcut: scanned PDFs have no text layer; add OCR (PyMuPDF + Tesseract) when needed.
        raise IngestError("No extractable text. The file may be a scanned image without OCR.")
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
        return [Page(i + 1, page.get_text("text")) for i, page in enumerate(doc)]


def _parse_docx(path: Path) -> str:
    import docx  # python-docx

    try:
        d = docx.Document(str(path))
    except Exception as e:
        raise IngestError(f"Could not open DOCX: {e}") from e
    # DOCX has no fixed pages; everything cites page 1, tables included as rows.
    parts = [p.text for p in d.paragraphs]
    for table in d.tables:
        parts += [" | ".join(c.text for c in row.cells) for row in table.rows]
    return "\n".join(parts)
