# ResearchFlow AI — Phase 2 API contract

Status: **implemented and tested** in `backend/` (11 API tests, fake models). Base URL `http://localhost:8000/api/v1`.
The frontend reaches it same-origin through a Next.js rewrite (`/api/*` → `:8000`), so cookies work without CORS.
OpenAPI: `GET /openapi.json`, interactive docs at `/docs`.

## Conventions
- Auth: httpOnly cookie `rf_session` (SameSite=Lax), set by register/login. Only a SHA-256 of the token is stored.
- Errors: FastAPI JSON `{"detail": "..."}`; 401 not signed in, 404 missing *or not yours* (ids of other users stay hidden),
  409 conflict, 413 too large, 415 unsupported type, 422 validation.
- Streams: `text/event-stream`, numbered `id:` lines, `: heartbeat` comments.

## Accounts (one account per email; logging in with the same email continues that account)
| Method | Path | Body | Result |
|---|---|---|---|
| POST | /auth/register | `{email, password (10–128), name?}` | 201 user, sets cookie; 409 if email exists |
| POST | /auth/login | `{email, password}` | 200 user, sets cookie; 401 wrong email/password |
| POST | /auth/logout | — | 204 |
| GET | /me | — | user `{id, email, name, created_at}` |

## Projects
| Method | Path | Notes |
|---|---|---|
| GET | /projects | `{items: [project]}` |
| POST | /projects | `{name, description?}` → 201 |
| GET/PATCH/DELETE | /projects/{pid} | PATCH `{name?, description?, allow_cloud_for_documents?}`; DELETE also removes files and vectors |

Project: `{id, name, description, created_at, allow_cloud_for_documents (default false), document_count}`.

## Documents
| Method | Path | Notes |
|---|---|---|
| POST | /projects/{pid}/documents/upload | multipart `file`; PDF/DOCX/TXT checked by magic bytes; ≤ 25 MB; 202 document + `duplicate` flag (same SHA-256 in the project returns the existing one) |
| GET | /projects/{pid}/documents | `{items: [document]}` |
| GET/DELETE | /documents/{did} | DELETE removes original file, chunks and vectors |
| GET | /documents/{did}/pages/{n} | `{document_id, page, pages, chunks: [{chunk_id, text}]}` for the evidence viewer |
| GET | /documents/{did}/events | SSE `document.status` with the document each time status changes; ends at `ready`/`failed` |

Document: `{id, project_id, filename, kind, size, status: queued|parsing|embedding|ready|failed, error, pages, chunks, created_at}`.

## Chat (quick and document modes)
`POST /chat` `{project_id, message, mode: "quick"|"document", document_ids?}` → SSE:

| Event | Data |
|---|---|
| `retrieval.completed` | `{passages: [{chunk_id, document_id, filename, page, passage, score}]}` |
| `model.selected` | `{provider: cloud|local, model, fallback, fallback_reason}` |
| `report.delta` | `{text}` streamed answer tokens |
| `job.completed` | `{message_id, answer, citations: [{n, chunk_id, document_id, filename, page, passage, score}], model, provider, fallback, fallback_reason, sources_used}` |
| `job.failed` | `{error}` user-readable |

Rules: the answer cites passages as `[n]`; markers that don't match a retrieved passage are removed. Quick mode searches the
project's documents when it has any; with none it answers from general knowledge with no citations, and says so.
Document mode with no ready documents → 409.

`GET /projects/{pid}/messages` → saved conversation `{items: [{id, role, mode, content, citations, model, provider, fallback, created_at}]}`.

## Usage and health
- `GET /usage` → `{today: [{provider, kind, requests, approx_tokens}], gemini: {configured, model, requests_today, daily_limit}, local: {model, embed_model}}`
- `GET /health/live` → `{status: "ok"}`

## Model routing (D-30, D-32)
Prompts containing uploaded text go to the local model unless the project sets `allow_cloud_for_documents`.
Otherwise Gemini first, local Qwen on any Gemini failure. Fallback never sends private text to the cloud.
Embeddings are always local (`bge-m3` via Ollama).

## Integration points for the other Phase 2 threads
- **Model gateway** — `backend/app/llm.py`: `stream_chat(user_id, messages, private, allow_cloud)` (async generator of
  `{"type":"model",...}` then `{"type":"delta","text"}`), `embed(user_id, texts) -> list[vector]`, `ModelUnavailable`.
  Replace the internals freely; keep these signatures, or tell the backend thread.
- **RAG** — `backend/app/ingest.py`: `process(doc_id, bytes)` updates `Document.status` and writes `Chunk` rows + Qdrant points
  with payload `{user_id, project_id, document_id}`; `delete_vectors(doc_id)`. `backend/app/rag.py`: `retrieve(db, user_id,
  project_id, query, document_ids) -> passages`, `build_messages`, `citations`, `strip_invalid`.
