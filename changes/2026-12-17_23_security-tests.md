# CR-0023 — Phase 4: security tests and report

| Field | Value |
|---|---|
| Date | 2026-12-17 |
| Phase | 4, workstream 4 (hardening) |
| Workflow | §14 security and failure workflows |

| Action | File |
|---|---|
| Added | `backend/tests/test_security.py`: login sweep and cross-user sweep over every API route, cookie flags, prompt injection |
| Updated | `ai_engine/tests/test_discovery.py`: SSRF cases for the metadata address, IPv6, numeric hosts and redirects |
| Added | `docs/SECURITY_REPORT.md`: controls, the tests that prove them, known gaps |

Result: no route answered without a login; all 57 id-taking routes answered 404 for another user's ids (12 of them
only after the test started sending schema-valid bodies; before that they stopped at validation and proved nothing).
No code change was needed. Backend suite: 75 passed.
