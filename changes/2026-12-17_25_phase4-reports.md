# CR-0025 — Phase 4: load test, test report, user manual

| Field | Value |
|---|---|
| Date | 2026-12-17 |
| Phase | 4, workstream 6 (deliverables) |
| Workflow | §16 tests and measured results; plan CR-0003 §7 "load test", "user manual, security and test reports"; D-25 |

| Action | File |
|---|---|
| Added | `backend/loadtest.py`: concurrent simulated users against a running app; p50/p95/max and errors per request |
| Added | `docs/TEST_REPORT.md`: every suite's result, benchmark numbers, load test at 20 and 50 users, what wasn't tested |
| Added | `docs/USER_MANUAL.md`: sign-up to export, every mode and screen, privacy, troubleshooting |

Load test (cloud sandbox, Docker stack, 4 vCPU): 50 concurrent users, 850 requests, 0 errors, ~130 req/s; list/open
p95 under 0.6 s. Question/research latency under load is not measured (models unavailable in the sandbox): run
`loadtest.py --ask` on the laptop.
Not done from the plan: Core Web Vitals re-measurement, demo video and presentation (owner-made), Terraform (not
needed: D-15 chose the laptop tunnel).
