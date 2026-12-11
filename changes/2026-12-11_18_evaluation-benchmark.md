# CR-0018 — Retrieval evaluation benchmark with measured results

- **Date:** 2026-12-11
- **Type:** Feature + measurement (Phase 3, evaluation workstream)
- **Status:** In review (branch `claude/project-thread-yxhcmo`, PR #10)
- **Inputs:** owner's request to finish Phase 3 following `docs/ResearchFlow_AI_WORKFLOW.md` §16 and Part E. Agreed scope: 50+ questions; compare keyword, vector, hybrid and hybrid+rerank; measure Recall@k, MRR, faithfulness and latency; put real measured results in the README.

## What changed

- `evaluation/dataset.jsonl` grew from 14 to 66 questions, and `evaluation/corpus/` from 4 to 14 notes. The new notes cover embeddings, vector indexes, query rewriting, citation verification, agentic RAG, knowledge graphs, PDF parsing, ranking metrics, prompt injection and scholarly sources. Most questions are paraphrased, and some target exact identifiers.
- `evaluation/run_eval.py` now:
  - runs each method separately and times every query after a warm-up;
  - with `--llm`, answers from each method's own top-k passages and scores faithfulness per method;
  - counts a model outage as `error` and a judge failure as `unverified`, instead of aborting the run or scoring them 0;
  - streams each row to stderr, and `--out` writes the summary plus all rows.
- Measured summaries are in `ai_engine/ai_engine/evaluation/results/`, with the results table in `ai_engine/README.md` and a short summary in the root `README.md`.

## Runs (owner's laptop, RTX 3050 6 GB, code = main after PRs 8 and 9 + this branch)

1. Retrieval pass on the GPU: `python -m ai_engine.evaluation.run_eval --out eval_retrieval.json`.
2. Faithfulness pass: `RF_DEVICE=cpu python -m ai_engine.evaluation.run_eval --llm --out eval_full.json`. It took about 30 minutes, produced 264 of 264 rows, with no errors and no unverified rows.

Earlier attempts, kept for the record:
- A first GPU retrieval run with the old sigmoid reranker scored the same Recall and MRR, with slower latency.
- A first `--llm` run crashed: Gemini returned 429, and Qwen then ran out of VRAM next to the BGE models. This led to the error handling above.
- A second run was stopped so that it could be repeated on main's reranker and Ollama context fixes (CR-0016).

The per-question files (`eval_full.json`, `eval_retrieval.json`) are on the laptop at `C:\Users\Shiva\Desktop\research_`.

## Tests

`pytest ai_engine/tests`: 40 passed in the cloud checkout. The one failure, `test_gateway_adapter_reads_real_completion`, needs `litellm`, which isn't installed there, and it passed on the laptop. The evaluation tests check that every question has a chunk containing its answer, that the LLM path scores faithfulness, and that a model outage is counted rather than crashing the run.

## Limitations

- The developer wrote both the corpus and the questions. This is a regression benchmark, not the human-validated set of 100–300 questions in workflow §16 (see D-26).
- Recall is near its ceiling, there are no no-answer, multilingual or adversarial questions, and no NDCG or citation-precision metrics yet.
- The faithfulness answers and judgements mixed Gemini Flash-Lite (about a third) and Qwen 2.5 7B, depending on Gemini rate limits. The judge is fallible.
- Latency varies between runs on the laptop.
