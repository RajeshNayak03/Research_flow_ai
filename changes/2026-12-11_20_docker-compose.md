# CR-0020 — Phase 4: whole app in Docker Compose

| Field | Value |
|---|---|
| Date | 2026-12-11 |
| Phase | 4 (deployment and hardening), workstream 1 of 6 |
| Workflow | §15 "Build versioned Docker images"; plan CR-0003 §7 "container images for every service" |
| Decision | D-51 |

## What changed

| Action | File |
|---|---|
| Added | `backend/Dockerfile`: Python 3.12 slim, CPU PyTorch, runs as a non-root user, health check on `/api/v1/health/live` |
| Added | `frontend/Dockerfile`: Node 22, production build, `API_URL` build arg for the `/api` proxy, runs as `node` |
| Added | `docker-compose.yml`: `backend` + `frontend`; data and Hugging Face models in named volumes; optional `ollama` profile |
| Added | `.dockerignore`: keeps `.env`, data, `node_modules`, `.git` and docs out of images |
| Updated | `README.md`: "Run with Docker" section; status line |

`docker compose up --build` then http://localhost:3000. Only port 3000 is published; the browser reaches the API through
the Next.js proxy, as it does without Docker.

## Tested (cloud container, 2026-12-11)

- Both images built. The backend was built with `TORCH_INDEX=https://pypi.org/simple` because the PyTorch CPU index
  is blocked in this sandbox; the default (CPU index) is what the laptop will use.
- `docker compose up`: backend became healthy, frontend started after it.
- Through `http://localhost:3000/api/v1`: health OK, register, create project, list projects.
- After `docker compose restart backend` the project was still there (volume `data`), and the non-root user wrote
  `researchflow.db` to `/data`.

## Not tested yet

- Uploading a document and getting an answer: the BGE models download from Hugging Face, which this sandbox cannot reach.
  Needs a run on the laptop.
- Reaching the laptop's Ollama from the container through `host.docker.internal`.
- GPU in Docker (RTX 3050 via WSL 2 + NVIDIA container toolkit). Until then the native backend is the GPU path.
