"""Settings read from environment variables, with defaults for the owner's laptop."""
import os
from pathlib import Path

DATA_DIR = Path(os.getenv("RF_DATA_DIR", "./data"))
EMBED_MODEL = os.getenv("RF_EMBED_MODEL", "BAAI/bge-m3")
RERANK_MODEL = os.getenv("RF_RERANK_MODEL", "BAAI/bge-reranker-v2-m3")
DEVICE = os.getenv("RF_DEVICE")  # None lets sentence-transformers pick cuda when available

CHUNK_TOKENS = int(os.getenv("RF_CHUNK_TOKENS", "400"))
CHUNK_OVERLAP = int(os.getenv("RF_CHUNK_OVERLAP", "60"))

# Retrieval funnel (workflow doc section 6): candidates -> fused -> reranked -> final
CANDIDATES = int(os.getenv("RF_CANDIDATES", "50"))
RERANK_TOP = int(os.getenv("RF_RERANK_TOP", "20"))
FINAL_K = int(os.getenv("RF_FINAL_K", "8"))
RRF_K = int(os.getenv("RF_RRF_K", "60"))
# Reranker logit below which a passage is treated as irrelevant (bge-reranker outputs raw logits).
MIN_RERANK_SCORE = float(os.getenv("RF_MIN_RERANK_SCORE", "-2.0"))
