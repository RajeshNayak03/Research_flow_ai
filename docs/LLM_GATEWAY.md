# Model gateway and external API clients

Status: implemented on branch `claude/project-thread-785vzh`. Offline tests pass (12/12); not yet run against
live Gemini, Ollama or the academic APIs (see Limitations). Decisions: D-30 (Gemini free tier + local Qwen),
D-32 (uploaded text stays local unless the project allows cloud).

Two top-level packages, so they don't collide with `backend/` or `ai_engine/`:

| Package | What it does |
|---|---|
| `llm_gateway/` | Every LLM call: routing, privacy rule, fallback, retries, timeouts, streaming, JSON/structured output, usage records |
| `external_apis/` | OpenAlex, Crossref, arXiv, Semantic Scholar and DuckDuckGo web search, normalized to one record shape |

Embeddings and reranking are not here: the backend/RAG threads run `bge-m3` locally.

## Routing

| Call | Route |
|---|---|
| `private=False` | Gemini (`CLOUD_MODEL`, or `CLOUD_LIGHT_MODEL` for `purpose` plan/rewrite), then local Qwen |
| `private=True` (prompt holds uploaded text) | local Qwen only |
| `private=True, allow_cloud=True` (project setting) | Gemini, then local Qwen |
| no `GEMINI_API_KEY` | local Qwen only |

Gemini gets `CLOUD_RETRIES` (default 2) LiteLLM retries with backoff on 429/5xx/timeouts, then the gateway
falls back to Qwen. A stream only falls back before its first token; after that it raises, so two models'
text is never spliced together. If every model fails: `ModelUnavailable` with one reason per model.

## Python interface

```python
import llm_gateway as g

# sync (not inside a running event loop)
text: str = g.complete(messages, purpose="answer", json_mode=False, max_tokens=None,
                       private=False, allow_cloud=False, user_id=None)
c: g.Completion = g.complete_with_meta(messages, ...)  # .text .provider .model .fallback .fallback_reason .usage .latency_ms
obj = g.structured(messages, MyPydanticModel, purpose="plan")  # validated instance; one repair retry

# async (FastAPI, LangGraph)
c = await g.acomplete(messages, ...)
obj = await g.astructured(messages, MyPydanticModel, ...)
async for ev in g.astream(messages, purpose="answer", private=..., allow_cloud=..., user_id=...):
    ...  # {"type":"model", provider, model, fallback, fallback_reason}  (once, before the first delta)
         # {"type":"delta", "text"}                                         (many)
         # {"type":"usage", prompt_tokens, completion_tokens, total_tokens} (last)

g.set_usage_sink(fn)  # fn(record) once per model attempt, including failed ones
# record = {user_id, kind:"chat", purpose, provider, model, latency_ms, fallback, ok,
#           prompt_tokens, completion_tokens, total_tokens}   (token keys absent when a call failed)
```

`messages` are OpenAI-style `{"role", "content"}` dicts. `purpose`: `plan`, `rewrite`, `answer`, `verify`,
`general`. Badge for the UI: `provider` + `model` + `fallback` (+ `fallback_reason`).

Backend hook-up: `backend/app/llm.py` keeps its `stream_chat(user_id, messages, private, allow_cloud)` and
`ModelUnavailable` and delegates to `g.astream(...)` (same event shape, plus a final `usage` event to drop
or store); register a sink at startup that writes `Usage` rows with real token counts.

## External APIs

```python
import external_apis as x
x.search(query, providers=None, limit=10)  # default: openalex, crossref, arxiv, semantic_scholar (parallel)
# -> {"results": [record...], "errors": {provider: msg}, "counts": {provider: n}}
x.openalex(q, limit) / x.crossref(...) / x.arxiv(...) / x.semantic_scholar(...) / x.web(...)  # -> [record]
# record = {title, authors, year, doi, url, abstract, venue, source, is_preprint, citations}
```

`search()` merges duplicates by DOI (else normalized title); the first provider's record wins and later ones
fill its empty fields; a published version clears `is_preprint`. A failing provider lands in `errors`
instead of raising, so the run log can say what was and wasn't searched.

## Settings (`backend/.env`, shared with the backend)

| Variable | Default |
|---|---|
| `GEMINI_API_KEY` | empty = local only |
| `CLOUD_MODEL` | `gemini/gemini-flash-latest` |
| `CLOUD_LIGHT_MODEL` | `gemini/gemini-flash-lite-latest` |
| `LOCAL_MODEL` | `ollama_chat/qwen3:8b` (exact name from `ollama list`; keep the `ollama_chat/` prefix, `ollama/` breaks JSON mode in litellm) |
| `OLLAMA_BASE` | `http://localhost:11434` |
| `CLOUD_TIMEOUT` / `LOCAL_TIMEOUT` / `CLOUD_RETRIES` | `60` / `180` seconds / `2` |
| `CONTACT_EMAIL` | optional, sent to OpenAlex/Crossref for their polite pool |
| `SEMANTIC_SCHOLAR_API_KEY` | optional; without it the shared public limit applies |

## Run

```
pip install -r llm_gateway/requirements.txt
python -m pytest llm_gateway external_apis      # offline
python -m llm_gateway.smoke                      # live: Gemini key, Ollama running
```

## Limitations

- Not run live yet: this environment blocks Google, the academic APIs and your localhost. Run the smoke script.
- Google no longer publishes free-tier per-model limits; check them in Google AI Studio. The `-latest`
  aliases avoid hard-coding a model that leaves the free tier.
- Free-tier Gemini prompts may be used by Google to improve its products, which is why uploads stay local by default.
- Qwen3 may print its reasoning inside `<think>` tags: stripped from `complete()`, not from streamed deltas.
- DuckDuckGo search (`ddgs`) is unofficial and rate-limited; fine for a personal project.
