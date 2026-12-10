"""ResearchFlow AI engine: ingestion, hybrid retrieval, cited answers and research agents."""
from .engine import (IngestError, answer, answer_stream, configure, delete_document, ingest_document,
                     run_research, search)
from .llm import set_llm
