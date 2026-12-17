# ResearchFlow AI — Security report

Status: 2026-12-17, Phase 4. Scope: the app as built on `main` plus the Docker setup. This lists what is enforced, the
test that proves it, and what is not covered. It makes no compliance claim. Workflow §14 is the requirement.

## Controls and evidence

| Area | Control | Proven by |
|---|---|---|
| Authentication | Every API route except register, login, logout, health and the published benchmark needs a session. The sweep reads the route table, so a new route without a login check fails the test | `backend/tests/test_security.py::test_every_route_but_login_and_health_needs_a_session` |
| Tenant isolation | Every route that takes a project, document, dataset, note, fact or research-run id answers 404 for another user's id. Request bodies are generated from the API schema, so the ownership check is reached, not a validation error. Body-addressed routes (chat, research, feedback) too | `test_security.py::test_no_route_accepts_another_users_ids`; `test_api.py::test_users_cannot_see_each_others_data`, `..._runs`; `ai_engine/tests/test_retrieval.py` (search filtered by project) |
| Passwords and sessions | Argon2 hashes; session cookie HttpOnly, SameSite=Lax, Secure when `COOKIE_SECURE=true`; login lockout after repeated failures; optional TOTP | `test_security.py::test_session_cookie_is_httponly_and_samesite`; `test_api.py::test_login_locks_after_five_wrong_passwords`; `test_account.py` (TOTP) |
| Prompt injection | Document and web text goes to the model only as numbered evidence in the user message; the system prompt says evidence is data, not instructions; citations may only name retrieved passages, invented ones are stripped | `test_security.py::test_instructions_inside_a_document_reach_the_model_only_as_quoted_evidence`; `test_api.py` citation tests |
| SSRF | URL import and paper download fetch http(s) only, and only when every resolved address is public; each redirect is checked again before it is followed; size cap | `ai_engine/tests/test_discovery.py::test_ssrf_guard_*` (loopback, private, link-local metadata, IPv6, numeric hosts, redirect to metadata); `test_api.py::test_add_url_refuses_private_hosts` |
| Uploads | Type checked from the content, 25 MB cap, per-user daily quota, optional ClamAV scan that fails closed | `test_api.py` (415, 413); `test_infra.py::test_clamav_refuses_infected_files_and_fails_closed`; EICAR refused in the Docker full stack (CR-0021) |
| Data analysis SQL | Read-only: a SQLite authorizer allows SELECT and reads only, on a private in-memory copy | `test_api.py::test_sql_over_datasets_is_read_only_and_bounded` |
| Secrets | `.env` never committed or copied into images (`.gitignore`, `.dockerignore`); Langfuse gets metadata only, never prompts or answers | review of the ignore files; `test_infra.py` |
| Backups | Backup files ignored by git and Docker; restore refuses archive paths that escape the data folder | `test_backup.py` |
| Account data | Export and delete of all a user's data | `test_api.py::test_account_export_and_delete_remove_everything` |

## Known gaps

- **DNS rebinding:** the SSRF guard resolves the host, then the HTTP client resolves it again. A hostile DNS server
  could answer differently the second time. Fix: connect to the checked address. Low risk on a single-user laptop.
- **HTTPS:** cookies are only marked Secure when `COOKIE_SECURE=true`; the Docker setup serves plain HTTP on
  localhost. A public demo must sit behind TLS (demo-host decision, D-15).
- **Demo passwords:** `docker-compose.full.yml` has default PostgreSQL/Neo4j passwords for local use; set
  `POSTGRES_PASSWORD` and `NEO4J_PASSWORD` before exposing anything.
- **Prompt injection** is reduced, not solved: a model can still be swayed by evidence text. Claim verification and
  citation checks limit the damage; no test proves a real model resists every attack.
- No penetration test, dependency scan results beyond CI's `pip-audit` / `npm audit`, or load test yet.
