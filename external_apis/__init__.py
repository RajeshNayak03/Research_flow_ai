"""Free academic and web search clients, normalized to one record shape. See docs/LLM_GATEWAY.md."""
from .academic import PROVIDERS, arxiv, crossref, openalex, search, semantic_scholar, web

__all__ = ["search", "openalex", "crossref", "arxiv", "semantic_scholar", "web", "PROVIDERS"]
