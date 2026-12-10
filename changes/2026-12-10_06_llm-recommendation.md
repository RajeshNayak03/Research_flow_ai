# CR-0006 — LLM model and provider recommendation (for D-06)

Status: **proposed**. The owner leans toward Claude; nothing is wired up until Phase 2.

## Recommendation

Use **Claude (Anthropic API) as the main provider**, called through a **LiteLLM gateway** so that the code never depends on one vendor. Route each task to the cheapest model that does it well:

| Role in ResearchFlow | Model | Model ID | Price per 1M tokens (input / output) | Why |
|---|---|---|---|---|
| Fast, high-volume work: query classification, routing, metadata extraction, chunk summaries, citation formatting checks | Claude Haiku 5.5 | `claude-haiku-5-5` | $0.10 / $0.50 | Very cheap and quick, 1M context |
| Main workhorse: research planning, answer synthesis with citations, report drafting, literature review sections | Claude Sonnet 5.5 | `claude-sonnet-5-5` | $2 / $10 | Strong quality at a moderate price |
| Hardest reasoning: Deep Research mode, contradiction and claim verification, final report review | Claude Opus 5.5 | `claude-opus-5-5` | $4 / $20 | Best reasoning in the regular lineup; use it where correctness matters most |
| Embeddings (RAG vector search) | Local model via Ollama or sentence-transformers, e.g. `bge-m3` or `nomic-embed-text` | — | Free | Anthropic does not offer an embeddings model; these run well on the RTX 3050 |
| Reranking | Local cross-encoder, e.g. `bge-reranker-v2-m3` | — | Free | Improves retrieval quality; runs locally |
| Offline / no-key development | Local 7–8B model via Ollama (4-bit), e.g. Llama or Qwen class | — | Free | Lets you build and test without spending API credit |

Prices are Anthropic's published API rates as of late 2026 and can change; check https://www.anthropic.com/pricing before budgeting. All three Claude models have a 1M-token context window.

Claude Fable 5.2 (`claude-fable-5-2`, $8 / $40) is the most capable model, but it costs twice as much as Opus 5.5. It is not needed for this project unless evaluation shows Opus falling short.

## Why this fits ResearchFlow

- The specification requires evidence-grounded answers with citations. Claude's API has built-in document citations, and Claude handles long sources well.
- The owner says budget is not a concern, but routing still matters: Haiku handles about 80% of calls at a tiny fraction of the cost.
- LiteLLM keeps the "provider-independent" requirement from the specification. Swapping or adding OpenAI, Gemini or a local model later is a config change, not a code change.
- Hardware (D-21): an RTX 3050 with 6 GB VRAM comfortably runs embedding and reranker models and small local LLMs, but not large ones. That is why generation goes to the API and retrieval runs locally.

## API keys and safety

1. Create an account in the Claude Console (https://platform.claude.com) and add billing credit.
2. Create an API key. Put it in `backend/.env` as `ANTHROPIC_API_KEY=...`. `.env*` is git-ignored; never commit a key or paste it into chat.
3. Set a monthly spend limit in the Console.
4. Phase 2 adds per-user usage tracking (the Usage page already shows the layout).

## Open points for the owner

- Confirm D-06 option (d).
- Whether to also add a second hosted provider (for example OpenAI or Gemini) for comparison in the evaluation phase, or keep Claude + local only.
