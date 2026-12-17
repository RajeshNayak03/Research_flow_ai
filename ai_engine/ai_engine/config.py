"""Settings read from environment variables, with defaults for the owner's laptop."""
import os
from pathlib import Path

DATA_DIR = Path(os.getenv("RF_DATA_DIR", "./data"))
QDRANT_URL = os.getenv("RF_QDRANT_URL")  # e.g. http://qdrant:6333; needed when a queue worker indexes (RF_QUEUE=celery)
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
# HyDE: also search with a short passage the model imagines would answer the question (retrieval aid only:
# it is never shown or cited). Off by default until the benchmark shows it helps (method "hyde+rerank").
HYDE = os.getenv("RF_HYDE", "0") == "1"
# Reranker logit below which a passage is treated as irrelevant (bge-reranker outputs raw logits).
MIN_RERANK_SCORE = float(os.getenv("RF_MIN_RERANK_SCORE", "-2.0"))

# Source discovery (papers and web) during research runs
DISCOVER_PER_PROVIDER = int(os.getenv("RF_DISCOVER_PER_PROVIDER", "5"))  # results asked from each provider per query
DISCOVER_NEW_PER_QUERY = int(os.getenv("RF_DISCOVER_NEW_PER_QUERY", "4"))  # new sources ingested per query
# Research agent (workflow §8): sub-questions searched at once, and each run's budget. Two at a time keeps one
# laptop GPU and the paper APIs' rate limits comfortable.
SUBTASK_CONCURRENCY = int(os.getenv("RF_SUBTASK_CONCURRENCY", "2"))
RUN_MAX_SECONDS = float(os.getenv("RF_RUN_MAX_SECONDS", "1800"))
RUN_MAX_MODEL_CALLS = int(os.getenv("RF_RUN_MAX_MODEL_CALLS", "60"))
RUN_MAX_SEARCH_CALLS = int(os.getenv("RF_RUN_MAX_SEARCH_CALLS", "24"))
FULLTEXT_PER_RUN = int(os.getenv("RF_FULLTEXT_PER_RUN", "3"))  # open-access PDFs downloaded per run
