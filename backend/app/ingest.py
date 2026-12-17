"""Upload pipeline. Parsing, chunking, embedding and indexing are done by ai_engine; the backend keeps
status, page text for the evidence viewer, and authorization."""
import ai_engine
from ai_engine.ingestion import parse
from ai_engine.ingestion.parse import CODE_EXT, LOW_OCR_CONFIDENCE

from . import jobs
from .db import Chunk, Document, SessionLocal


def detect_kind(filename: str, head: bytes) -> str | None:
    """Trust the bytes, not just the extension."""
    ext = filename.lower().rsplit(".", 1)[-1]
    if ext == "pdf" and head.startswith(b"%PDF"):
        return "pdf"
    if ext in ("docx", "pptx") and head.startswith(b"PK\x03\x04"):
        return ext
    if ext in ("txt", "md") and b"\x00" not in head:
        return "txt"
    if "." + ext in CODE_EXT and b"\x00" not in head:  # source code for technical research
        return "code"
    return None


def ocr_summary(pages) -> dict | None:
    """Which pages were read with OCR, and which of them the reader should double-check (workflow §5)."""
    scanned = [p for p in pages if p.ocr_confidence is not None]
    if not scanned:
        return None
    return {"pages": [p.number for p in scanned],
            "mean_confidence": round(sum(p.ocr_confidence for p in scanned) / len(scanned), 1),
            "low_confidence_pages": [p.number for p in scanned if p.ocr_confidence < LOW_OCR_CONFIDENCE]}


@jobs.job
def process(doc_id: str, path: str) -> None:
    """Runs as a background task. shortcut: in-process task (D-35), move to a worker queue when runs get long."""
    with SessionLocal() as db:
        doc = db.get(Document, doc_id)
        try:
            doc.status = "parsing"; db.commit()
            pages = parse(path)  # same text ai_engine indexes, so citation char offsets line up in the viewer
            db.add_all(Chunk(document_id=doc.id, page=p.number, idx=0, text=p.text, ocr_confidence=p.ocr_confidence)
                       for p in pages)
            doc.ocr = ocr_summary(pages)
            doc.regions = {str(p.number): p.regions for p in pages if p.regions} or None
            doc.status = "embedding"; db.commit()
            r = ai_engine.ingest_document(doc.project_id, doc.id, path, title=doc.filename)
            doc.pages, doc.chunks, doc.status = max(p.number for p in pages), r["chunks"], "ready"
            db.commit()
            if doc.replaces and (old := db.get(Document, doc.replaces)) and old.status == "ready":
                delete_index(old.project_id, old.id)  # the new version takes over search; the old one stays readable
                old.status = "superseded"
                db.commit()
        except Exception as e:
            db.rollback()
            doc = db.get(Document, doc_id)
            db.query(Chunk).filter_by(document_id=doc_id).delete()
            doc.status = "failed"
            doc.error = str(e) if isinstance(e, ai_engine.IngestError) else \
                "Processing failed. If this keeps happening, check that the embedding model is installed (see backend/README.md)."
            db.commit()


def delete_index(project_id: str, doc_id: str) -> None:
    ai_engine.delete_document(project_id, doc_id)
