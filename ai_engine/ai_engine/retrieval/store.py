"""Embedded Qdrant (no Docker) for dense vectors, plus BM25 built from the same payloads.

Embedded Qdrant locks its folder to one process, so this module owns the only client.
"""
import re
import threading
import uuid

from qdrant_client import QdrantClient, models
from rank_bm25 import BM25Okapi

from .. import config

_TOKEN = re.compile(r"\w+", re.UNICODE)


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def collection_name(embed_model: str) -> str:
    # One collection per embedding model, so vectors from different models never mix.
    return "chunks__" + re.sub(r"[^a-z0-9]+", "_", embed_model.lower()).strip("_")


class Store:
    def __init__(self, embedder, path: str | None = None):
        """path=None uses RF_QDRANT_URL (a Qdrant server) if set, else RF_DATA_DIR/qdrant; ':memory:' for tests."""
        self.embedder = embedder
        self.collection = collection_name(embedder.name)
        # Embedded Qdrant locks its folder to one process; a queue worker and the API share a server instead.
        self.shared = path is None and bool(config.QDRANT_URL)
        if path == ":memory:":
            self.client = QdrantClient(location=":memory:")
        elif self.shared:
            self.client = QdrantClient(url=config.QDRANT_URL)
        else:
            p = path or str(config.DATA_DIR / "qdrant")
            self.client = QdrantClient(path=p)
        self._lock = threading.Lock()
        self._bm25: dict[str, tuple] = {}  # project_id -> (BM25Okapi, [point payloads])
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                self.collection,
                vectors_config=models.VectorParams(size=embedder.dim, distance=models.Distance.COSINE),
            )
            # shortcut: embedded Qdrant ignores payload indexes and filters by scanning; fine on a laptop.

    # ---- writes -------------------------------------------------------------
    def add(self, project_id: str, doc_id: str, title: str, chunks) -> int:
        vectors = self.embedder.embed([c.text for c in chunks])
        points = [
            models.PointStruct(
                # Deterministic ids make re-ingesting the same document idempotent.
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{project_id}/{doc_id}/{i}")),
                vector=v,
                payload={"project_id": project_id, "doc_id": doc_id, "title": title, "chunk": i,
                         "page": c.page, "text": c.text, "char_start": c.char_start, "char_end": c.char_end,
                         "ocr_confidence": c.ocr_confidence},
            )
            for i, (c, v) in enumerate(zip(chunks, vectors))
        ]
        with self._lock:
            self.delete(project_id, doc_id)
            for i in range(0, len(points), 256):
                self.client.upsert(self.collection, points[i:i + 256])
            self._bm25.pop(project_id, None)
        return len(points)

    def delete(self, project_id: str, doc_id: str) -> None:
        self.client.delete(self.collection, points_selector=models.FilterSelector(
            filter=self._filter(project_id, [doc_id])))
        self._bm25.pop(project_id, None)

    # ---- reads --------------------------------------------------------------
    @staticmethod
    def _filter(project_id: str, doc_ids: list[str] | None = None) -> models.Filter:
        must = [models.FieldCondition(key="project_id", match=models.MatchValue(value=project_id))]
        if doc_ids:
            must.append(models.FieldCondition(key="doc_id", match=models.MatchAny(any=doc_ids)))
        return models.Filter(must=must)

    def dense(self, project_id: str, query: str, limit: int, doc_ids=None) -> list[dict]:
        hits = self.client.query_points(
            self.collection, query=self.embedder.embed([query])[0],
            query_filter=self._filter(project_id, doc_ids), limit=limit, with_payload=True,
        ).points
        return [dict(h.payload, id=str(h.id)) for h in hits]

    def sparse(self, project_id: str, query: str, limit: int, doc_ids=None) -> list[dict]:
        bm25, payloads = self._project_bm25(project_id)
        if not payloads:
            return []
        scores = bm25.get_scores(tokenize(query))
        order = sorted(range(len(payloads)), key=lambda i: scores[i], reverse=True)
        out = [payloads[i] for i in order if scores[i] > 0]
        if doc_ids:
            out = [p for p in out if p["doc_id"] in doc_ids]
        return out[:limit]

    def passages(self, project_id: str, doc_ids=None) -> list[dict]:
        """Every indexed passage of a project (or of some of its documents), each document in reading order."""
        _, payloads = self._project_bm25(project_id)
        return sorted((p for p in payloads if not doc_ids or p["doc_id"] in doc_ids), key=lambda p: (p["doc_id"], p["chunk"]))

    def points(self, project_id: str, ids: list[str], doc_ids=None) -> list[dict]:
        """Passages by id, in the given order, limited to the project (and documents) like every other read."""
        if not ids:
            return []
        got = {str(p.id): dict(p.payload, id=str(p.id)) for p in self.client.retrieve(self.collection, ids, with_payload=True)}
        return [got[i] for i in ids if i in got and got[i]["project_id"] == project_id
                and (not doc_ids or got[i]["doc_id"] in doc_ids)]

    def _project_bm25(self, project_id: str):
        # shortcut: BM25 is rebuilt in memory per project after each change; fine for a few
        # thousand chunks. Move to Qdrant sparse vectors (IDF modifier) if projects grow large.
        with self._lock:
            if self.shared and project_id in self._bm25 and self.client.count(
                    self.collection, count_filter=self._filter(project_id), exact=True).count != len(self._bm25[project_id][1]):
                # another process (a queue worker) changed this project. shortcut: a change that keeps the chunk
                # count equal goes unnoticed until the next one; add a version counter if that matters.
                self._bm25.pop(project_id)
            if project_id not in self._bm25:
                payloads, offset = [], None
                while True:
                    pts, offset = self.client.scroll(self.collection, scroll_filter=self._filter(project_id),
                                                     limit=1024, offset=offset, with_payload=True)
                    payloads += [dict(p.payload, id=str(p.id)) for p in pts]
                    if offset is None:
                        break
                bm25 = BM25Okapi([tokenize(p["text"]) for p in payloads]) if payloads else None
                self._bm25[project_id] = (bm25, payloads)
            return self._bm25[project_id]
