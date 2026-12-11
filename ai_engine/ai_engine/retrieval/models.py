"""Local BGE embedding and reranking models, loaded once and kept on the GPU when there is one."""
from functools import lru_cache

from .. import config


@lru_cache(maxsize=1)
def _embedder():
    from sentence_transformers import SentenceTransformer

    m = SentenceTransformer(config.EMBED_MODEL, device=config.DEVICE)
    if m.device.type == "cuda":
        m.half()  # bge-m3 in fp16 is ~1.1 GB, fits next to the reranker in 6 GB VRAM
    return m


@lru_cache(maxsize=1)
def _reranker():
    from sentence_transformers import CrossEncoder

    m = CrossEncoder(config.RERANK_MODEL, device=config.DEVICE, max_length=512)
    if m.model.device.type == "cuda":
        m.model.half()
    return m


class BGEEmbedder:
    name = config.EMBED_MODEL

    @property
    def dim(self) -> int:
        return _embedder().get_sentence_embedding_dimension()

    def embed(self, texts: list[str]) -> list[list[float]]:
        return _embedder().encode(texts, batch_size=16, normalize_embeddings=True).tolist()


class BGEReranker:
    def score(self, query: str, passages: list[str]) -> list[float]:
        if not passages:
            return []
        m = _reranker()
        # Raw logits: newer sentence-transformers apply a sigmoid by default, which saturates at 1.0 in fp16 and
        # breaks both the ranking ties and MIN_RERANK_SCORE (a logit threshold). The kwarg was renamed in v4.
        import inspect

        import torch
        kw = {k: torch.nn.Identity() for k in ("activation_fn", "activation_fct") if k in inspect.signature(m.predict).parameters}
        return m.predict([(query, p) for p in passages], batch_size=16, **kw).tolist()
