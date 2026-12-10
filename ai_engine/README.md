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

## Use

```python
import ai_engine
ai_engine.ingest_document("proj1", "doc1", "paper.pdf", "My paper")
ai_engine.answer("proj1", "What dataset did they use?")
ai_engine.run_research("proj1", "Compare the methods and their limitations", on_event=print)
```

## Pipeline

1. **Ingestion** (`ingestion/`): PDF per page (PyMuPDF), DOCX and TXT/MD as page 1. Chunks of 400 words with 60 overlap that never cross a page, with character offsets in the page.
2. **Index** (`retrieval/store.py`): one Qdrant collection per embedding model, payload `project_id, doc_id, title, page, text, char_start, char_end`. Deterministic point ids make re-ingestion idempotent. BM25 is built per project from the same payloads.
3. **Retrieval** (`retrieval/hybrid.py`): for each query (original + LLM rewrites), BM25 and dense top 50, fused with reciprocal rank fusion (k=60), top 20 reranked by the cross-encoder against the original question, top 8 kept. Passages under the reranker threshold are dropped so the system can say "insufficient evidence".
4. **Answer** (`rag/`): passages labelled `[E1]..[En]`; the model must cite them; invented ids are stripped; an answer with no valid citation is returned as `uncited`, not as grounded.
5. **Research agent** (`agents/research.py`, LangGraph): plan sub-questions → retrieve for each → synthesize → verify every claim (numbers checked deterministically, then one batched LLM judgement) → if claims are weak and loops remain, write new queries and retrieve again (max 2 loops by default) → report keeps verified claims and lists the removed ones as limitations.
6. **Evaluation** (`evaluation/`): `python -m ai_engine.evaluation.run_eval [--llm]` compares BM25, dense, hybrid and hybrid+rerank with Recall@k and MRR, and with `--llm` scores faithfulness. The bundled 14 questions over 4 short notes are a smoke test written by the developer, not a validated benchmark.

## Tests

`pytest ai_engine/tests` runs the whole pipeline with a hashed bag-of-words embedder, a word-overlap reranker and a scripted LLM, so it needs no GPU, downloads or API key.
