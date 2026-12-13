"""Off-by-default production switches: PostgreSQL migrations, job queue, ClamAV, Neo4j projection, Langfuse."""
import socket
import struct
import threading
import time

from app import config, db as dbm, graphdb, jobs, tracing
from conftest import signup
from test_api import ASK, project, upload, wait_status

GRAPH = {"entities": [{"name": "Transformers", "type": "method"}, {"name": "self attention", "type": "concept"}],
         "relations": [{"source": "Transformers", "target": "self attention", "label": "rely on", "passage": "P2"}]}


def test_migrations_build_exactly_the_models(tmp_path):
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext
    from sqlalchemy import create_engine

    eng = create_engine(f"sqlite:///{tmp_path / 'm.db'}")
    dbm.migrate(eng)
    with eng.connect() as c:
        diff = compare_metadata(MigrationContext.configure(c), dbm.Base.metadata)
    assert diff == [], f"models changed without a migration: add one (see backend/README.md): {diff}"


class FakeCelery:
    def __init__(self):
        self.sent = []

    def send_task(self, name, args):
        self.sent.append((name, args))


def test_celery_queue_sends_jobs_by_name_and_the_worker_runs_them(client, fake, monkeypatch):
    q = FakeCelery()
    monkeypatch.setattr(config, "QUEUE", "celery")
    monkeypatch.setattr(jobs, "_app", q)
    signup(client)
    pid = project(client)
    did = upload(client, pid).json()["id"]
    assert q.sent == [("researchflow.run", ["process", [did, q.sent[0][1][1][1]]])]  # ingestion goes to the queue
    assert client.get(f"/api/v1/documents/{did}").json()["status"] == "queued"
    jobs.run(*q.sent.pop()[1])  # what the worker does
    assert client.get(f"/api/v1/documents/{did}").json()["status"] == "ready"

    fake.model.graph = GRAPH
    client.post(f"/api/v1/projects/{pid}/graph", json={})
    [(_, (name, args))] = q.sent
    assert name == "_graph_job" and args[0] == pid
    jobs.run(name, args)
    assert client.get(f"/api/v1/projects/{pid}/graph").json()["relations"]

    import pytest
    with pytest.raises(KeyError):
        jobs.run("os.system", ["true"])  # only registered jobs run


def test_queued_research_run_stops_when_cancelled_in_the_database(client, fake, monkeypatch):
    q = FakeCelery()
    monkeypatch.setattr(config, "QUEUE", "celery")
    monkeypatch.setattr(jobs, "_app", q)
    signup(client)
    pid = project(client)
    upload(client, pid)
    jobs.run(*q.sent.pop()[1])
    run = client.post("/api/v1/research", json={"project_id": pid, "question": ASK}).json()
    jobs.run(*q.sent.pop()[1])  # the planner
    wait_status(client, run["id"], "awaiting_approval")
    client.post(f"/api/v1/research/{run['id']}/approve", json={"subquestions": []})
    name, args = q.sent.pop()[1]
    assert name == "queued_research_job"
    jobs.run(name, args)
    assert client.get(f"/api/v1/research/{run['id']}").json()["status"] == "completed"


def fake_clamd(reply_for):
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen()

    def serve():
        while True:
            try:
                c, _ = srv.accept()
            except OSError:
                return
            with c:
                buf = b""
                while not buf.startswith(b"zINSTREAM\0") or not _complete(buf[10:]):
                    buf += c.recv(65536)
                c.sendall(reply_for(_payload(buf[10:])))
    threading.Thread(target=serve, daemon=True).start()
    return srv


def _chunks(b):
    while len(b) >= 4:
        (n,) = struct.unpack("!L", b[:4])
        if n == 0 or len(b) < 4 + n:
            yield n, b[4:4 + n]
            return
        yield n, b[4:4 + n]
        b = b[4 + n:]


def _complete(b):
    return any(n == 0 for n, _ in _chunks(b))


def _payload(b):
    return b"".join(d for n, d in _chunks(b) if n)


def test_clamav_refuses_infected_files_and_fails_closed(client, fake, monkeypatch):
    srv = fake_clamd(lambda data: b"stream: Eicar-Test-Signature FOUND\0" if b"EICAR" in data else b"stream: OK\0")
    monkeypatch.setattr(config, "CLAMAV", f"127.0.0.1:{srv.getsockname()[1]}")
    signup(client)
    pid = project(client)
    assert upload(client, pid).status_code == 202
    bad = client.post(f"/api/v1/projects/{pid}/datasets", files={"file": ("x.csv", b"a,b\nEICAR,1\n")})
    assert bad.status_code == 422 and "Eicar-Test-Signature" in bad.json()["detail"]
    srv.close()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        closed = s.getsockname()[1]
    monkeypatch.setattr(config, "CLAMAV", f"127.0.0.1:{closed}")
    assert upload(client, pid, name="other.pdf").status_code == 503


class FakeNeo4j:
    def __init__(self):
        self.runs = []

    def session(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def run(self, q, **kw):
        self.runs.append((q, kw))


def test_neo4j_projection_follows_the_graph(client, fake, monkeypatch):
    neo = FakeNeo4j()
    monkeypatch.setattr(config, "NEO4J_URL", "bolt://neo4j:7687")
    monkeypatch.setattr(graphdb, "_driver", neo)
    signup(client)
    pid = project(client)
    did = upload(client, pid).json()["id"]
    fake.model.graph = GRAPH
    client.post(f"/api/v1/projects/{pid}/graph", json={})
    for _ in range(100):
        if neo.runs:
            break
        time.sleep(0.05)
    delete, ents, rels = neo.runs[-3:]
    assert "DETACH DELETE" in delete[0] and delete[1]["pid"] == pid
    assert {e["name"] for e in ents[1]["ents"]} == {"Transformers", "self attention"}
    assert rels[1]["rels"][0]["label"] == "rely on" and rels[1]["rels"][0]["filename"] == "paper.pdf"
    client.delete(f"/api/v1/documents/{did}")
    assert neo.runs[-2][1]["ents"] and neo.runs[-1][1]["rels"] == []  # the relation went with its document


def test_langfuse_gets_metadata_only(monkeypatch):
    sent = []
    monkeypatch.setattr(config, "LANGFUSE_KEYS", ("pk", "sk"))
    monkeypatch.setattr(tracing.httpx, "post", lambda url, json, auth, timeout: sent.append((url, json, auth)))
    monkeypatch.setattr(tracing, "_started", False)
    tracing.record({"purpose": "answer", "provider": "local", "model": "ollama/qwen", "latency_ms": 12, "ok": True,
                    "prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15, "user_id": "u1"})
    for _ in range(100):
        if sent:
            break
        time.sleep(0.02)
    url, body, auth = sent[0]
    assert url.endswith("/api/public/ingestion") and auth == ("pk", "sk")
    [ev] = body["batch"]
    assert ev["type"] == "generation-create" and ev["body"]["model"] == "ollama/qwen" and ev["body"]["usage"]["total"] == 15
    assert not {"input", "output"} & set(ev["body"])  # no prompt or answer text, ever
