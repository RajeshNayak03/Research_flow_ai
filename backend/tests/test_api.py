from app import rag
import llm_gateway.config as gw_config
from conftest import events, make_pdf, signup

PDF = make_pdf(["Cover page about nothing", "Transformers rely on self attention to model tokens"])
ASK = "How do transformers rely on self attention to model tokens?"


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
    assert doc["chunks"] >= 1
    assert upload(client, pid).json()["duplicate"] is True
    ev = events(client.get(f"/api/v1/documents/{d['id']}/events").text)
    assert ev[-1][1]["status"] == "ready"


def test_upload_rejects_fake_pdf_and_big_files(client, monkeypatch):
    from app import config
    signup(client)
    pid = project(client)
    assert upload(client, pid, b"MZ not a pdf", "evil.pdf").status_code == 415
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 10)
    assert upload(client, pid).status_code == 413


def test_document_answer_is_local_with_checked_citations(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    r = client.post("/api/v1/chat", json={"project_id": pid, "message": ASK, "mode": "document"})
    ev = dict(events(r.text))
    assert ev["retrieval.completed"]["passages"][0]["page"] == 2
    done = ev["job.completed"]
    assert done["status"] == "answered" and done["provider"] == "local"
    assert [c["n"] for c in done["citations"]] == [1] and done["citations"][0]["page"] == 2
    assert "[1]" in done["answer"] and "[E" not in done["answer"]
    answer_calls = [c for c in fake.model.calls if c["purpose"] == "answer"]
    assert answer_calls and all(c["private"] and c["route"] == ["local"] for c in answer_calls)  # never Gemini


def test_invented_citation_is_dropped_and_marked_uncited(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    fake.model.answer_text = "Made up claim [E99]."
    done = dict(events(client.post("/api/v1/chat", json={"project_id": pid, "message": ASK}).text))["job.completed"]
    assert done["status"] == "uncited" and done["citations"] == [] and "[E99]" not in done["answer"]


def test_cloud_allowed_routes_document_prompts_to_gemini_first(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    client.patch(f"/api/v1/projects/{pid}", json={"allow_cloud_for_documents": True})
    done = dict(events(client.post("/api/v1/chat", json={"project_id": pid, "message": ASK}).text))["job.completed"]
    assert done["provider"] == "cloud"
    assert [c["route"] for c in fake.model.calls if c["purpose"] == "answer"] == [["cloud", "local"]]


def test_quick_without_documents_uses_gemini_then_falls_back(client, fake):
    signup(client)
    pid = project(client)
    done = dict(events(client.post("/api/v1/chat", json={"project_id": pid, "message": "What is RAG?"}).text))["job.completed"]
    assert done["provider"] == "cloud" and done["citations"] == [] and done["status"] == "general"
    assert "No documents were searched" in fake.lite.calls[0]["messages"][0]["content"]
    assert client.get("/api/v1/usage").json()["gemini"]["requests_today"] == 1
    fake.lite.fail.add(gw_config.CLOUD_MODEL)
    done = dict(events(client.post("/api/v1/chat", json={"project_id": pid, "message": "What is RAG?"}).text))["job.completed"]
    assert done["provider"] == "local" and done["fallback"] is True


def test_all_models_down_reports_failure(client, fake):
    signup(client)
    pid = project(client)
    fake.lite.fail |= {gw_config.CLOUD_MODEL, gw_config.LOCAL_MODEL}
    ev = dict(events(client.post("/api/v1/chat", json={"project_id": pid, "message": "hi"}).text))
    assert "No model available" in ev["job.failed"]["error"]


def test_deep_research_streams_progress_and_verified_claims(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    ev = events(client.post("/api/v1/chat", json={"project_id": pid, "message": ASK, "mode": "deep"}).text)
    names = [e for e, _ in ev]
    assert "research.progress" in names and names[-1] == "job.completed"
    done = ev[-1][1]
    assert done["status"] == "completed" and done["claims"][0]["verdict"] == "supported"
    assert done["claims"][0]["citations"] == [1] and done["citations"][0]["page"] == 2
    assert all(c["private"] for c in fake.model.calls if c["purpose"] in ("answer", "verify"))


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
    ev = dict(events(client.post("/api/v1/chat", json={"project_id": other, "message": ASK}).text))
    assert all(p["document_id"] != did for p in ev["retrieval.completed"]["passages"])


def test_delete_document_removes_it_from_search(client):
    import ai_engine
    signup(client)
    pid = project(client)
    did = upload(client, pid).json()["id"]
    assert ai_engine.search(pid, ASK)
    assert client.delete(f"/api/v1/documents/{did}").status_code == 204
    assert ai_engine.search(pid, ASK) == []


def test_renumber_maps_evidence_ids_in_order_of_use():
    cites = [{"evidence_id": f"E{i}", "doc_id": "d", "title": "t", "page": i, "text": "x"} for i in (1, 2, 3)]
    text, out = rag.renumber("A [E3]. B [E1, E3]. C [E9].", cites)
    assert text == "A [1]. B [2][1]. C ." and [(c["n"], c["page"]) for c in out] == [(1, 3), (2, 1)]
