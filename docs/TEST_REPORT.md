# ResearchFlow AI — Test report

Status: 2026-12-17, end of Phase 4. Every number below was measured; where it was measured is stated. Workflow §16
(test types) and D-25 (non-functional targets are measured, not assumed) are the requirements.

## 1. Automated tests

Run on branch `claude/project-thread-2qbqfw` (main through PR 36 + Phase 4), in the backend Docker image, no network,
fake models (the suites never need Ollama, Gemini or the BGE downloads). CI (PR 13) runs the same suites on every PR.

| Suite | Command | Result |
|---|---|---|
| Backend API (auth, projects, uploads, chat, research, exports, quotas, account, infra switches, backups, security sweeps) | `cd backend && python -m pytest -q` | 75 passed |
| AI engine (ingestion, OCR, retrieval, RAG, agents, review, graph, discovery, SSRF, evaluation) | `cd ai_engine && PYTHONPATH=.. python -m pytest -q` | 82 passed, 1 skipped (OCR test: Tesseract not installed in that run) |
| Model gateway and academic API clients | `python -m pytest -q llm_gateway external_apis` | 21 passed |
| Frontend unit tests | `cd frontend && npm test` | 10 passed (3 files) |
| Frontend type check | `cd frontend && npm run typecheck` | no errors |
| Lint | `ruff check . --select E9,F` | 1 unused import in `backend/tests/conftest.py` on main (CI PR 13 handles it) |

Security tests are described in `docs/SECURITY_REPORT.md`; backup/restore in `changes/2026-12-17_22_backups.md`.

## 2. Retrieval and answer quality (owner's laptop, RTX 3050 6 GB)

Full tables and method in `ai_engine/README.md` "Evaluation results".

| Benchmark | Best method | Recall@5 | MRR | nDCG@5 |
|---|---|---|---|---|
| Own 152-question set (126 answerable, 26 no-answer), 2026-12-13 | Hybrid + reranker | 0.980 | 0.972 | 0.962 |
| SciFact dev, 300 expert-labelled claims over 5,183 abstracts, 2026-12-13 | Hybrid + reranker | 0.936 | 0.870 | 0.881 |

Answers on the 152-question set (Gemini Flash-Lite, Qwen 2.5 7B fallback): faithfulness 0.913 to 0.918 across methods;
all 26 no-answer questions were refused by every method. CI runs a retrieval benchmark gate on the 66-question subset on every PR.

## 3. Load test

`backend/loadtest.py`: each simulated user signs up, creates a project, then 5 rounds of list projects / open
project / list documents. Run 2026-12-17 against the Docker stack (`docker compose up`, SQLite, one backend process)
in the cloud sandbox: 4 vCPU, 15 GB RAM, client on the same machine.

20 concurrent users, 340 requests in 2.7 s (128 req/s), 0 errors:

| Request | n | p50 ms | p95 ms | max ms |
|---|---|---|---|---|
| register | 20 | 1275 | 1571 | 1757 |
| create project | 20 | 89 | 458 | 700 |
| list projects | 100 | 64 | 98 | 133 |
| open project | 100 | 64 | 85 | 163 |
| list documents | 100 | 60 | 87 | 144 |

50 concurrent users, 850 requests in 6.4 s (133 req/s), 0 errors:

| Request | n | p50 ms | p95 ms | max ms |
|---|---|---|---|---|
| register | 50 | 1907 | 2986 | 3576 |
| create project | 50 | 655 | 1609 | 1962 |
| list projects | 250 | 190 | 533 | 1262 |
| open project | 250 | 191 | 462 | 671 |
| list documents | 250 | 177 | 441 | 849 |

Reading it: the API itself handles 50 concurrent users without errors; throughput levels off at ~130 req/s because
one Python process serves everything. Registration is slow on purpose: Argon2 password hashing is deliberately expensive, and 20 to 50 sign-ups at once queue for the CPU.

Not measured: questions and research runs under load. Their latency is the model's (the benchmark above has
per-query retrieval latency; a Qwen answer takes seconds to a minute on the laptop), and the sandbox cannot download
the models. On the laptop: `python backend/loadtest.py --users 5 --rounds 2 --ask`.

## 4. Manual end-to-end runs

- Laptop, native (Phases 2–3): upload, cited answers, deep research with plan approval, discovery, reports and exports,
  recorded in `changes/2026-12-10_15` to `2026-12-11_19` and PRs 4, 11, 12, 34.
- Laptop, Docker (2026-12-17): fresh clone, `docker compose up --build`, sign-up and research working (CR-0021).
- Cloud sandbox, Docker full stack: PostgreSQL, Celery worker, Qdrant, Neo4j and ClamAV up; EICAR refused (CR-0021).

## 5. Not tested

- Core Web Vitals re-measurement (plan §7) and accessibility audit tooling.
- Public demo link: tunnel set up, not yet reachable from the laptop (Cloudflare error 1033); set aside by the owner.
- GPU inside Docker; Tesseract inside the Docker image (sandbox blocks the Debian mirror).
