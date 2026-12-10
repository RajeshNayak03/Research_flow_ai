# CR-0006 / CR-0007 — LLM models and providers (D-30)

Status: **approved (D-30, 2026-12-10)**. It replaces the earlier Claude-first plan (D-06, superseded). Nothing is wired up until Phase 2.

## Decision

The owner's budget is $0, so every part of the stack is free:

| Role in ResearchFlow | Choice | Cost |
|---|---|---|
| Main LLM: planning, answer synthesis with citations, report drafting, verification | **Google Gemini API, free tier** (key from Google AI Studio) | Free, within free-tier rate limits |
| Fallback when the free quota runs out or there is no internet; day-to-day development | **Qwen 7B/8B, 4-bit, via Ollama** (already installed on the owner's laptop) | Free, local |
| Embeddings (RAG vector search) | **BGE `bge-m3`**, local | Free |
| Reranking | **BGE `bge-reranker-v2-m3`**, local | Free |
| Gateway | **LiteLLM**: one interface for Gemini, Ollama and any provider added later | Free, open source |

Claude (Anthropic API) stays an optional later upgrade. Thanks to LiteLLM, adding it is a config change, not a code change.

## Why this fits

- No spending is needed, and the specification's "provider-independent" requirement still holds through LiteLLM.
- Hardware (D-21): the RTX 3050 with 6 GB VRAM runs a 4-bit Qwen 7B/8B, BGE embeddings and the reranker comfortably. Anything larger goes to Gemini.
- The free cloud tier plus a local fallback means research runs keep working when the free quota is used up.

## Points to check at the start of Phase 2

Free tiers change often, so check these on the day:

1. Which Gemini models the free tier currently includes, and their requests-per-minute and per-day limits. The app must queue and retry, then fall back to Qwen when it hits a limit.
2. Google's data-use terms for the free tier: whether prompts may be used to improve Google products. This matters for private uploaded documents. Default: send private documents to local Qwen only, unless the owner accepts the terms.
3. Get the key from Google AI Studio and put it in `backend/.env` as `GEMINI_API_KEY=...`. `.env*` is git-ignored; never commit the key or paste it into chat.
