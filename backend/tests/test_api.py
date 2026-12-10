from app import config, ingest, rag
from conftest import events, make_pdf, signup

PDF = make_pdf(["Cover page about nothing", "Transformers rely on self attention to model tokens"])


def upload(c, pid, data=PDF, name="paper.pdf"):
    return c.post(f"/api/v1/projects/{pid}/documents/upload", files={"file": (name, data)})


def project(c, name="P"):
    return c.post("/api/v1/projects", json={"name": name}).json()["id"]


def test_register_login_same_email_continues_account(client):
    uid = signup(client).json()["id"]
    pid = project(client)
    assert client.post("/api/v1/auth/register", json={"email": "A@x.com", "password": "password123"}).status_code == 409
    client.post("/api/v1/auth/logout")
    assert client.get("/api/v1/me").status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "a@x.com", "password": "wrong-pass"}).status_code == 401
    r = client.post("/api/v1/auth/login", json={"email": "A@X.com", "password": "password123"})
    assert r.json()["id"] == uid
    assert [p["id"] for p in client.get("/api/v1/projects").json()["items"]] == [pid]


def test_upload_parses_pages_and_dedupes(client):
    signup(client)
    pid = project(client)
    d = upload(client, pid).json()
    doc = client.get(f"/api/v1/documents/{d['id']}").json()
    assert doc["status"] == "ready" and doc["pages"] == 2, doc
    assert "self attention" in client.get(f"/api/v1/documents/{d['id']}/pages/2").json()["chunks"][0]["text"]
    assert upload(client, pid).json()["duplicate"] is True
    ev = events(client.get(f"/api/v1/documents/{d['id']}/events").text)
    assert ev[-1][1]["status"] == "ready"


def test_upload_rejects_fake_pdf_and_big_files(client, monkeypatch):
    signup(client)
    pid = project(client)
    assert upload(client, pid, b"MZ not a pdf", "evil.pdf").status_code == 415
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 10)
    assert upload(client, pid).status_code == 413


def test_document_answer_is_local_with_checked_citations(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    r = client.post("/api/v1/chat", json={"project_id": pid, "message": "How do transformers model tokens?", "mode": "document"})
    ev = dict(events(r.text))
    assert ev["retrieval.completed"]["passages"][0]["page"] == 2
    done = ev["job.completed"]
    assert done["provider"] == "local" and [c["n"] for c in done["citations"]] == [1]
    assert done["citations"][0]["page"] == 2
    assert "[9]" not in done["answer"]  # the model cited a passage it never got
    assert all(c["model"] == config.LOCAL_MODEL for c in fake.calls)  # private text never reached Gemini


def test_cloud_allowed_uses_gemini_and_falls_back_locally(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    client.patch(f"/api/v1/projects/{pid}", json={"allow_cloud_for_documents": True})
    fake.fail.add(config.CLOUD_MODEL)
    done = dict(events(client.post("/api/v1/chat", json={"project_id": pid, "message": "transformers"}).text))["job.completed"]
    assert [c["model"] for c in fake.calls] == [config.CLOUD_MODEL, config.LOCAL_MODEL]
    assert done["provider"] == "local" and done["fallback"] is True and done["fallback_reason"]


def test_quick_without_documents_uses_gemini_and_has_no_citations(client, fake):
    signup(client)
    pid = project(client)
    done = dict(events(client.post("/api/v1/chat", json={"project_id": pid, "message": "What is RAG?"}).text))["job.completed"]
    assert done["provider"] == "cloud" and done["citations"] == []
    assert "No documents were searched" in fake.calls[0]["messages"][0]["content"]
    assert client.get("/api/v1/usage").json()["gemini"]["requests_today"] == 1


def test_all_models_down_reports_failure(client, fake):
    signup(client)
    pid = project(client)
    fake.fail |= {config.CLOUD_MODEL, config.LOCAL_MODEL}
    ev = dict(events(client.post("/api/v1/chat", json={"project_id": pid, "message": "hi"}).text))
    assert "No model available" in ev["job.failed"]["error"]


def test_users_cannot_see_each_others_data(client):
    signup(client, "a@x.com")
    pid = project(client)
    did = upload(client, pid).json()["id"]
    client.post("/api/v1/auth/logout")
    signup(client, "b@x.com")
    other = project(client)
    for url in (f"/api/v1/projects/{pid}", f"/api/v1/documents/{did}", f"/api/v1/documents/{did}/pages/1",
                f"/api/v1/projects/{pid}/documents", f"/api/v1/projects/{pid}/messages"):
        assert client.get(url).status_code == 404, url
    assert client.post("/api/v1/chat", json={"project_id": pid, "message": "x"}).status_code == 404
    assert client.post("/api/v1/chat", json={"project_id": other, "message": "x", "document_ids": [did]}).status_code == 404
    upload(client, other, make_pdf(["unrelated text about cooking"]))
    ev = dict(events(client.post("/api/v1/chat", json={"project_id": other, "message": "transformers attention"}).text))
    assert all(p["document_id"] != did for p in ev["retrieval.completed"]["passages"])


def test_delete_document_removes_vectors(client):
    signup(client)
    pid = project(client)
    did = upload(client, pid).json()["id"]
    assert client.delete(f"/api/v1/documents/{did}").status_code == 204
    assert ingest.qdrant.count(ingest.COLLECTION).count == 0


def test_chunks_never_cross_pages():
    pieces = ingest.chunk([(1, "a " * 500), (2, "b " * 10)], size=350, overlap=60)
    assert [p for p, _ in pieces] == [1, 1, 2]
    assert all(set(t.split()) <= {"a"} for p, t in pieces if p == 1)


def test_citations_only_reference_given_passages():
    ps = [{"chunk_id": "c1", "page": 3}]
    assert [c["n"] for c in rag.citations("x [1] y [2] [0]", ps)] == [1]
    assert rag.strip_invalid("x [1] y [2]", 1) == "x [1] y "
