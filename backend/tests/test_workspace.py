"""Workspace: notes and bookmarks, feedback, document versions, long-term memory facts."""
from conftest import events, make_pdf, signup
from test_api import ASK, project, upload


def test_new_upload_with_same_name_becomes_version_two(client):
    signup(client)
    pid = project(client)
    v1 = upload(client, pid).json()
    v2 = upload(client, pid, make_pdf(["Transformers rely on self attention, revised edition"])).json()
    assert v2["replaces"] == v1["id"] and v2["version"] == 2 and v2["duplicate"] is False
    docs = {d["id"]: d for d in client.get(f"/api/v1/projects/{pid}/documents").json()["items"]}
    assert docs[v1["id"]]["status"] == "superseded" and docs[v2["id"]]["status"] == "ready"
    hits = client.post("/api/v1/chat", json={"project_id": pid, "message": ASK}).text
    done = dict(events(hits))["job.completed"]
    assert {c["document_id"] for c in done["citations"]} == {v2["id"]}  # the old version is out of search
    assert client.get(f"/api/v1/documents/{v1['id']}/pages/1").status_code == 200  # still readable
    other = upload(client, pid, make_pdf(["Different file"]), "other.pdf").json()
    assert other["replaces"] is None and other["version"] == 1


def test_notes_and_bookmarks(client):
    signup(client)
    pid = project(client)
    did = upload(client, pid).json()["id"]
    assert client.post(f"/api/v1/projects/{pid}/notes", json={"text": " "}).status_code == 422
    n = client.post(f"/api/v1/projects/{pid}/notes", json={"text": "Check the sample size"}).json()
    b = client.post(f"/api/v1/projects/{pid}/notes", json={"kind": "bookmark", "target": {
        "type": "passage", "document_id": did, "page": 2, "char_start": 0, "char_end": 12, "text": "Transformers", "x": 1}}).json()
    assert b["target"] == {"type": "passage", "document_id": did, "page": 2, "char_start": 0, "char_end": 12,
                           "text": "Transformers", "filename": "paper.pdf"}
    assert [x["id"] for x in client.get(f"/api/v1/projects/{pid}/notes", params={"kind": "bookmark"}).json()["items"]] == [b["id"]]
    assert client.patch(f"/api/v1/notes/{n['id']}", json={"text": "Sample size is 120"}).json()["text"] == "Sample size is 120"
    other = project(client, "Q")
    bad = {"kind": "bookmark", "target": {"type": "document", "document_id": did}}
    assert client.post(f"/api/v1/projects/{other}/notes", json=bad).status_code == 422
    signup(client, "b@x.com")
    assert client.delete(f"/api/v1/notes/{n['id']}").status_code == 404
    assert client.post(f"/api/v1/projects/{pid}/notes", json={"text": "x"}).status_code == 404


def test_feedback_on_an_answer_replaces_the_earlier_rating(client):
    signup(client)
    pid = project(client)
    upload(client, pid)
    mid = dict(events(client.post("/api/v1/chat", json={"project_id": pid, "message": ASK}).text))["job.completed"]["message_id"]
    fb = {"target_type": "message", "target_id": mid, "rating": -1, "reasons": ["wrong citation"], "comment": "page off"}
    assert client.post("/api/v1/feedback", json=fb).status_code == 201
    assert client.post("/api/v1/feedback", json=fb | {"rating": 1, "reasons": []}).status_code == 201
    out = client.get(f"/api/v1/projects/{pid}/feedback").json()
    assert (out["helpful"], out["not_helpful"], len(out["items"])) == (1, 0, 1)
    assert client.post("/api/v1/feedback", json=fb | {"target_id": "nope"}).status_code == 404


def test_memory_facts_are_editable_and_used_to_read_follow_ups(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    f = client.post(f"/api/v1/projects/{pid}/facts", json={"text": "My topic is transformer efficiency"}).json()
    client.patch(f"/api/v1/facts/{f['id']}", json={"text": "My topic is transformer attention"})
    client.post("/api/v1/chat", json={"project_id": pid, "message": "What does my topic rely on?"})
    rewrite = [c for c in fake.model.calls if c["purpose"] == "rewrite" and "standalone question" in c.get("prompt", "")]
    assert "- My topic is transformer attention" in rewrite[0]["prompt"]
    assert [x["text"] for x in client.get(f"/api/v1/projects/{pid}/facts").json()["items"]] == ["My topic is transformer attention"]
    assert client.delete(f"/api/v1/facts/{f['id']}").status_code == 204
    assert client.get(f"/api/v1/projects/{pid}/facts").json()["items"] == []
