"""Free academic and web search clients, normalized to one record shape. See docs/LLM_GATEWAY.md."""
from .academic import PROVIDERS, arxiv, crossref, openalex, pubmed, search, semantic_scholar, updates, web

__all__ = ["search", "updates", "openalex", "crossref", "arxiv", "semantic_scholar", "pubmed", "web", "PROVIDERS"]
