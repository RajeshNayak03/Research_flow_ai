# ai_engine — ingestion, hybrid retrieval, cited answers, research agents

Everything runs locally and free: PyMuPDF parsing, BGE-M3 embeddings and the BGE reranker on the GPU, embedded Qdrant (no Docker), BM25, LangGraph. LLM calls go through the project's `llm_gateway`. Interface for the backend: [`docs/AI_ENGINE_INTERFACE.md`](../docs/AI_ENGINE_INTERFACE.md).

## Install (Windows, RTX 3050)

```powershell
cd research_flow_ai
python -m venv .venv; .venv\Scripts\activate
# CUDA build of PyTorch first (check https://pytorch.org for the current command)
pip install torch --index-url https://download.pytorch.org/whl/cu124
pip install -e ".\ai_engine[models,dev]"
```

The first run downloads `BAAI/bge-m3` (~2.3 GB) and `BAAI/bge-reranker-v2-m3` (~2.3 GB) from Hugging Face. In fp16 they use about 2.5 GB of VRAM together, which leaves room for nothing else large; if Qwen runs on the same GPU through Ollama and memory runs out, set `RF_DEVICE=cpu` (slower ingestion, still fine for a few documents).

### OCR for scanned PDFs (Tesseract)

Scanned PDFs have no text layer, so they are read with [Tesseract OCR](https://github.com/tesseract-ocr/tesseract). Install the program once (the `pytesseract` Python package alone is not enough):

- Windows: the installer from <https://github.com/UB-Mannheim/tesseract/wiki>. It doesn't add itself to PATH, so set `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe` in `backend/.env`.
- Ubuntu/Debian: `sudo apt install tesseract-ocr`. macOS: `brew install tesseract`.
- Other languages: install the language pack and set `RF_OCR_LANG`, e.g. `eng+deu`.

Without Tesseract, text PDFs still work; a scanned one fails with a message saying to install it.

## Use

```python
import ai_engine
ai_engine.ingest_document("proj1", "doc1", "paper.pdf", "My paper")
ai_engine.answer("proj1", "What dataset did they use?")
ai_engine.run_research("proj1", "Compare the methods and their limitations", on_event=print)
```

## Pipeline

1. **Ingestion** (`ingestion/`): PDF per page (PyMuPDF). Layout-aware: two-column pages are read column by column, tables found by PyMuPDF become Markdown rows, and a page with no text layer but an image is OCR'd with Tesseract at 300 dpi; its mean word confidence is stored with every passage from it, and pages under 80 are flagged as uncertain in the viewer, the citations and the report's limitations. DOCX is split into pages at page breaks (explicit ones and the ones Word saved from its last layout); TXT/MD is page 1. Chunks of 400 words with 60 overlap that never cross a page, with character offsets in the page.
2. **Index** (`retrieval/store.py`): one Qdrant collection per embedding model, payload `project_id, doc_id, title, page, text, char_start, char_end`. Deterministic point ids make re-ingestion idempotent. BM25 is built per project from the same payloads.
3. **Retrieval** (`retrieval/hybrid.py`): for each query (original + LLM rewrites, plus a HyDE passage when `RF_HYDE=1`: a short passage the model imagines would answer the question, used only to search, never shown or cited), BM25 and dense top 50, fused with reciprocal rank fusion (k=60), top 20 reranked by the cross-encoder against the original question, top 8 kept. Passages under the reranker threshold are dropped so the system can say "insufficient evidence".
4. **Answer** (`rag/`): passages labelled `[E1]..[En]`; the model must cite them; invented ids are stripped; an answer with no valid citation is returned as `uncited`, not as grounded.
5. **Research agent** (`agents/research.py`, LangGraph supervisor): plan sub-questions → one subtask per query (discover papers/web, then retrieve), run `RF_SUBTASK_CONCURRENCY` (2) at a time → synthesize → verify every claim (numbers checked deterministically, then one batched LLM judgement) → if claims are weak and loops remain, write new queries and retrieve again (max 2 loops by default) → report keeps verified claims and lists the removed ones as limitations. Every finished step is checkpointed (SQLite), so `run_research(run_id=..., resume=True)` continues an interrupted run. Each run has a time, model-call and search budget (`agents/budget.py`); when one runs out the report is built from the last checkpoint and marked partial.
6. **Evaluation** (`evaluation/`): `python -m ai_engine.evaluation.run_eval [--llm] [--out file.json]` compares BM25, dense, hybrid and hybrid+rerank (and, with `--llm`, hyde+rerank) on Recall@k, MRR, Precision@k, NDCG@k and per-query latency over `benchmark.jsonl` (152 questions, 26 of them with no answer in the notes). With `--llm` it also answers each question from each method's passages and scores faithfulness and abstention accuracy (abstaining is right exactly when the answer isn't in the notes). The reranker threshold's own abstention is reported as `no_answer_filtered` and `answerable_filtered`. Results below are from the earlier 66-question run (`dataset.jsonl`, the first 66 questions of the benchmark, which the CI gate still uses).

## Evaluation results

### 152-question benchmark, retrieval (measured 2026-12-13)

`benchmark.jsonl` on the owner's laptop (RTX 3050 6 GB), k = 5: 126 answerable questions and 26 whose answer is not in the notes. Recall, MRR and NDCG are over the answerable questions.

| Method | Recall@5 | MRR | NDCG@5 | Latency per query (GPU) |
|---|---|---|---|---|
| Keyword (BM25) | 0.937 | 0.869 | 0.870 | 0.5 ms |
| Vector (BGE-M3) | 0.956 | 0.890 | 0.897 | 51 ms |
| Hybrid (RRF, k=60) | 0.940 | 0.921 | 0.914 | 56 ms |
| Hybrid + reranker | **0.980** | **0.972** | **0.962** | 582 ms |

- The ranking matches the 66-question run: fusion beats either method alone on MRR, and the reranker adds the most.
- The reranker's relevance threshold filtered out 88.5% of the no-answer questions before any model saw them, but it also filtered out 4% of the answerable ones. That is the trade-off of the threshold in `config.py`.
- Answer faithfulness and abstention accuracy on this set come from the `--llm` run, below when it is recorded.

### 66-question run (measured 2026-12-11)

Measured on the owner's laptop (RTX 3050 6 GB) with the code on `main` plus this evaluation. Summaries are in [`evaluation/results/`](ai_engine/evaluation/results/), and a run writes every per-question row with `--out`.

**Set-up:** 66 questions over 14 short notes about retrieval and research tooling (53 chunks of 60 words), k = 5. A passage counts as relevant if it comes from the right note and contains the answer phrase. Embeddings: `BAAI/bge-m3`. Reranker: `BAAI/bge-reranker-v2-m3` over the top 20 fused candidates.

| Method | Recall@5 | MRR | p50 latency (GPU) | Faithfulness | Answered |
|---|---|---|---|---|---|
| Keyword (BM25) | 0.955 | 0.873 | 0.3 ms | 0.879 | 65/66 |
| Vector (BGE-M3) | 0.955 | 0.905 | 17.9 ms | 0.894 | 66/66 |
| Hybrid (RRF, k=60) | 0.955 | 0.939 | 17.7 ms | 0.896 | 65/66 |
| Hybrid + reranker | **0.977** | **0.955** | 127.7 ms | 0.870 | 63/66 |

- **Ranking:** hybrid fusion lifts MRR from 0.873 (BM25) and 0.905 (dense) to 0.939, and the cross-encoder lifts it to 0.955 and Recall@5 to 0.977, for about 110 ms more per query on the GPU.
- **Faithfulness** is the share of an answer's claims the verifier judged supported (partial counts half), averaged over answered questions. Numbers in a claim are checked deterministically first. The differences between methods (0.870 to 0.896) are within the noise of 66 questions, so this run does not show a faithfulness gain from reranking. The reranker's relevance threshold made it abstain on 3 questions, more than the other methods.
- **Models:** answers and judgements used the gateway's normal routing. Gemini Flash-Lite answered about a third of the questions (21 to 24 per method), and local Qwen 2.5 7B answered the rest after the Gemini free tier returned rate limits. The same models acted as judge, and a judge model is fallible (workflow §16).
- **Latency** is retrieval only, measured per query after a warm-up, from the GPU retrieval pass. In the faithfulness pass, BGE ran on the CPU so Qwen had the GPU: there, p50 was 129 ms for dense and 4.5 s for hybrid + reranker. Latency also varied between GPU runs (an earlier run measured 94 ms for dense), so treat it as an order of magnitude.

**Limits, stated plainly:** one person wrote both the notes and the questions, so this is a regression benchmark, not the human-validated 100–300 question benchmark the workflow asks for (§16, D-26). Recall is near its ceiling for three methods, so MRR is the more informative column. The benchmark now adds 60 answerable and 26 no-answer questions with NDCG@k, Precision@k and abstention accuracy (same author, so the same caveat applies); its retrieval results are above. There are still no multilingual or adversarial questions and no citation precision. The next step is a public set such as SciFact or QASPER (D-26) through `--corpus/--dataset`.

### Full benchmark with answers (measured 2026-12-13)

All 152 questions, k = 5, on the owner's laptop. Answers came from Gemini Flash-Lite, with Qwen 2.5 7B as the fallback. Retrieval ran on the CPU so Qwen could keep the GPU, so these latencies are CPU latencies. Recall, MRR and nDCG matched the GPU retrieval run: hybrid + reranker was best, with recall 0.980 and MRR 0.972.

| Method | Faithfulness | Abstention accuracy | Answered / not enough evidence | p50 latency (CPU) |
|---|---|---|---|---|
| Keyword (BM25) | 0.918 | 0.961 | 120 / 32 | 0.5 ms |
| Vector (BGE-M3) | 0.913 | 0.974 | 122 / 30 | 162 ms |
| Hybrid (RRF) | 0.917 | 0.987 | 124 / 28 | 144 ms |
| Hybrid + reranker | 0.915 | 0.967 | 121 / 31 | 4.2 s |

- Every method refused all 26 no-answer questions. Abstention accuracy is below 1 only because some answerable questions were refused: 6 with BM25, 4 dense, 2 hybrid and 5 hybrid + reranker.
- 79 to 82% of answers were fully scored, meaning they were answered, cited and checked. About 104 answers per method came from Gemini and the rest from Qwen. For hybrid + reranker, the reranker blocked some questions before any model was asked.
- The reranker took 4.2 s on the CPU in this pass, against about 0.6 s on the GPU.
- The result files are on the laptop and are not in `evaluation/results/` yet. Earlier runs recorded the GPU name as the device even when retrieval ran on the CPU. `device` now records where the models actually ran, and every run also records `prompt_version`.

### SciFact (public, expert-annotated)

`python -m ai_engine.evaluation.scifact [--claims N] [--docs N] [--llm] [--out file.json]` downloads SciFact (Wadden et al., 2020, CC BY-NC 2.0) once into `~/.cache/researchflow/scifact`. It indexes the 5,183 abstracts and runs the 300 dev claims through the same four retrieval methods. Retrieval is scored per document: the hit must be an abstract annotated as evidence. With `--llm`, each claim is also fact-checked against its top-k passages, and the label (supported, contradicted or insufficient) is compared with the gold label. The dev set has 124 supported, 64 contradicted and 112 insufficient claims.

Retrieval, measured 2026-12-13 on the owner's laptop (GPU, all 300 claims, of which 188 have evidence, k = 5):

| Method | Recall@5 | MRR | nDCG@5 | p50 latency |
|---|---|---|---|---|
| Keyword (BM25) | 0.879 | 0.776 | 0.797 | 29 ms |
| Vector (BGE-M3) | 0.886 | 0.774 | 0.798 | 110 ms |
| Hybrid (RRF) | 0.912 | 0.829 | 0.844 | 155 ms |
| Hybrid + reranker | 0.936 | 0.870 | 0.881 | 619 ms |

The methods rank in the same order as on our own benchmark, so hybrid + reranker is also best on this public, expert-labelled set. The `--llm` label check has not finished yet.

### Prompts

Every model prompt is a text file in `ai_engine/prompts/`. `prompts.VERSION` is a hash of all of them. It is saved with every evaluation run and every research report, and shown on the Evaluation page, so a result can be traced to the prompts that produced it.

## Tests

`pytest ai_engine/tests` runs the whole pipeline with a hashed bag-of-words embedder, a word-overlap reranker and a scripted LLM, so it needs no GPU, downloads or API key.
