"""Upload pipeline: validate -> parse with page numbers -> chunk -> embed (local) -> index."""
import io

from docx import Document as Docx
from pypdf import PdfReader
from qdrant_client import QdrantClient, models

from . import config, llm
from .db import Chunk, Document, SessionLocal

COLLECTION = "chunks"
qdrant: QdrantClient | None = None


def init_qdrant(location: str | None = None) -> None:
    global qdrant
    qdrant = QdrantClient(location=":memory:") if location == ":memory:" else QdrantClient(path=str(config.DATA_DIR / "qdrant"))


def detect_kind(filename: str, head: bytes) -> str | None:
    """Trust the bytes, not just the extension."""
    ext = filename.lower().rsplit(".", 1)[-1]
    if ext == "pdf" and head.startswith(b"%PDF"):
        return "pdf"
    if ext == "docx" and head.startswith(b"PK\x03\x04"):
        return "docx"
    if ext in ("txt", "md") and b"\x00" not in head:
        return "txt"
    return None


def parse(kind: str, data: bytes) -> list[tuple[int, str]]:
    """Returns (page_number, text). DOCX and TXT have no real pages, so they count as page 1."""
    if kind == "pdf":
        return [(i + 1, p.extract_text() or "") for i, p in enumerate(PdfReader(io.BytesIO(data)).pages)]
    if kind == "docx":
        return [(1, "\n".join(p.text for p in Docx(io.BytesIO(data)).paragraphs))]
    return [(1, data.decode("utf-8", errors="replace"))]


def chunk(pages: list[tuple[int, str]], size: int = 350, overlap: int = 60) -> list[tuple[int, str]]:
    """Word windows (~500 tokens, ~80 overlap) that never cross a page, so every citation has one exact page."""
    out = []
    for page, text in pages:
        words = text.split()
        for start in range(0, len(words), size - overlap):
            piece = " ".join(words[start:start + size])
            if piece:
                out.append((page, piece))
            if start + size >= len(words):
                break
    return out


def ensure_collection(dim: int) -> None:
    if not qdrant.collection_exists(COLLECTION):
        qdrant.create_collection(COLLECTION, vectors_config=models.VectorParams(size=dim, distance=models.Distance.COSINE))


def process(doc_id: str, data: bytes) -> None:
    """Runs as a background task. shortcut: in-process task, move to a worker queue (Celery) in Phase 3A."""
    with SessionLocal() as db:
        doc = db.get(Document, doc_id)
        try:
            doc.status = "parsing"; db.commit()
            pages = parse(doc.kind, data)
            pieces = chunk(pages)
            if not pieces:
                raise ValueError("No text found. Scanned PDFs need OCR, which arrives in Phase 3B.")
            doc.pages, doc.status = len(pages), "embedding"; db.commit()
            rows = [Chunk(document_id=doc.id, page=p, idx=i, text=t) for i, (p, t) in enumerate(pieces)]
            vecs = llm.embed(doc.user_id, [r.text for r in rows])
            ensure_collection(len(vecs[0]))
            db.add_all(rows); db.flush()
            qdrant.upsert(COLLECTION, [
                models.PointStruct(id=r.id, vector=v, payload={"user_id": doc.user_id, "project_id": doc.project_id,
                                                               "document_id": doc.id})
                for r, v in zip(rows, vecs)])
            doc.chunks, doc.status = len(rows), "ready"; db.commit()
        except Exception as e:
            db.rollback()
            doc = db.get(Document, doc_id)
            doc.status, doc.error = "failed", _safe_error(e)
            db.commit()


def _safe_error(e: Exception) -> str:
    if isinstance(e, ValueError):
        return str(e)
    if "Connection" in type(e).__name__ or "connect" in str(e).lower():
        return "Embedding model not reachable. Start Ollama and run `ollama pull bge-m3`, then upload again."
    return "Processing failed. Try uploading again."


def delete_vectors(doc_id: str) -> None:
    if qdrant.collection_exists(COLLECTION):
        qdrant.delete(COLLECTION, models.FilterSelector(filter=models.Filter(must=[
            models.FieldCondition(key="document_id", match=models.MatchValue(value=doc_id))])))
