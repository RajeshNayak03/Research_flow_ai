"""Literature review: screening with PRISMA counts, themes and gaps, retraction checks, claim stances, duplicates."""
import time

from conftest import make_pdf, signup
from test_api import project, upload
from test_evidence_reports import OTHER, deep_run

CORAL = make_pdf(["Coral reefs bleach when ocean temperature rises, a field study of 40 reefs."])


def until(get, done, timeout=5):
    for _ in range(int(timeout / 0.05)):
        if done(v := get()):
            return v
        time.sleep(0.05)
    raise AssertionError(v)


def test_screening_decisions_overrides_and_prisma(client, fake):
    signup(client)
    pid = project(client)
    a = upload(client, pid).json()["id"]
    b = upload(client, pid, CORAL, "coral.pdf").json()["id"]
    assert client.post(f"/api/v1/projects/{pid}/screening", json={}).status_code == 409  # no criteria yet
    crit = {"inclusion": ["Studies of transformers"], "exclusion": ["Field studies of reefs"]}
    assert client.put(f"/api/v1/projects/{pid}/criteria", json=crit).status_code == 200
    fake.model.review["screen"] = {"decision": "exclude", "criterion": "Field studies of reefs", "reason": "reefs",
                                   "evidence_id": "E1"}
    assert client.post(f"/api/v1/projects/{pid}/screening", json={}).json() == {"started": 2}
    s = until(lambda: client.get(f"/api/v1/projects/{pid}/screening").json(),
              lambda s: all(i["screening"] and i["screening"].get("by") for i in s["items"]))
    by = {i["id"]: i["screening"] for i in s["items"]}
    assert by[b]["decision"] == "exclude" and by[b]["evidence"]["doc_id"] == b
    # You include the first one: it overrides the model and survives re-screening.
    r = client.patch(f"/api/v1/documents/{a}/screening", json={"decision": "include", "reason": "on topic"}).json()
    assert r["screening"]["by"] == "user" and r["screening"]["model"]["decision"] == "exclude"
    assert client.post(f"/api/v1/projects/{pid}/screening", json={"redo": True}).json() == {"started": 1}
    s = until(lambda: client.get(f"/api/v1/projects/{pid}/screening").json(),
              lambda s: all(i["screening"].get("by") for i in s["items"]))
    p = s["prisma"]
    assert (p["identified"], p["duplicates"], p["screened"], p["included"], p["excluded"]) == (2, 0, 2, 1, 1)
    assert p["excluded_by"] == {"Field studies of reefs": 1} and p["identified_by"]["uploads"] == 2
    # New criteria clear the model's decisions, not yours.
    client.put(f"/api/v1/projects/{pid}/criteria", json={"inclusion": ["Anything"], "exclusion": []})
    by = {i["id"]: i["screening"] for i in client.get(f"/api/v1/projects/{pid}/screening").json()["items"]}
    assert by[a]["by"] == "user" and by[b] is None
    assert all(c["private"] for c in fake.model.calls)


def test_themes_and_gaps_use_included_sources(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    upload(client, pid, OTHER, "other.pdf")
    upload(client, pid, CORAL, "coral.pdf")
    fake.model.review["themes"] = {"themes": [{"group": 1, "name": "Self attention", "summary": "Sources differ [E1]."}]}
    fake.model.review["gaps"] = {"gaps": [{"gap": "No study measures cost.", "why": "theme 1", "themes": [1]}]}
    r = client.post(f"/api/v1/projects/{pid}/review", json={})
    assert r.status_code == 202 and r.json()["review"]["sources"] == 3
    rv = until(lambda: client.get(f"/api/v1/projects/{pid}/review").json()["review"], lambda v: v["status"] != "running")
    assert rv["status"] == "done", rv
    assert rv["themes"] and rv["themes"][0]["name"] == "Self attention" and rv["gaps"][0]["themes"] == [1]
    assert {e["evidence_id"] for e in rv["evidence"]} >= set(rv["themes"][0]["evidence_ids"])
    # Once screening includes sources, themes use only those.
    items = client.get(f"/api/v1/projects/{pid}/screening").json()["items"]
    for i in items[:1]:
        client.patch(f"/api/v1/documents/{i['id']}/screening", json={"decision": "include"})
    assert client.post(f"/api/v1/projects/{pid}/review", json={}).status_code == 409  # one included source is not enough


def test_retraction_check_flags_sources_and_runs(client, fake, monkeypatch):
    import external_apis
    from test_api import PAPERS, fake_search
    fake_search(monkeypatch, PAPERS[:1])
    asked = []

    def updates(doi):
        asked.append(doi)
        return [{"kind": "retraction", "type": "retraction", "label": "Retraction", "source": "retraction-watch",
                 "notice_doi": "10.9/notice", "date": "2024-01-02"}]
    monkeypatch.setattr(external_apis, "updates", updates)
    signup(client)
    pid = project(client)
    upload(client, pid)
    run = client.post("/api/v1/research", json={"project_id": pid, "question": "How do transformers model tokens?",
                                                "providers": ["openalex"]}).json()
    from test_api import wait_status
    wait_status(client, run["id"], "awaiting_approval")
    client.post(f"/api/v1/research/{run['id']}/approve", json={"subquestions": []})
    wait_status(client, run["id"], "completed", "failed")
    assert client.post(f"/api/v1/projects/{pid}/integrity").json() == {"started": 1}  # the upload has no DOI
    refs = until(lambda: client.get(f"/api/v1/projects/{pid}/references").json()["items"],
                 lambda rs: any((r["integrity"] or {}).get("updates") for r in rs))
    paper = next(r for r in refs if r["integrity"])
    assert asked == [PAPERS[0]["doi"]] and paper["integrity"]["updates"][0]["kind"] == "retraction"
    from app.main import _integrity_notes  # a run that cites it lists this under limitations
    (note,) = _integrity_notes([{"document_id": paper["document_id"]}, {"document_id": paper["document_id"]}])
    assert "was retracted (2024-01-02)" in note


def test_claims_carry_per_citation_stances(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    orig = fake.model.__class__.__call__

    def with_stances(self, messages, **kw):
        text, meta = orig(self, messages, **kw)
        if kw.get("purpose") == "verify" and '"verdicts"' in text:
            import json
            import re
            data = json.loads(text)
            ids = re.findall(r"^  \[(E\d+)\]", messages[-1]["content"], re.M)
            for v in data["verdicts"]:
                v["stances"] = {i: "supports" for i in ids}
            text = json.dumps(data)
        return text, meta
    fake.model.__class__.__call__ = with_stances
    try:
        done = deep_run(client, pid)
    finally:
        fake.model.__class__.__call__ = orig
    claim = done["result"]["claims"][0]
    assert claim["stances"] and {s["citation"] for s in claim["stances"]} <= set(claim["citations"])
    assert all(s["stance"] == "supports" for s in claim["stances"])
    md = client.get(f"/api/v1/research/{done['id']}/export?format=md").text
    assert f"Sources: [{claim['stances'][0]['citation']}] supports" in md


def test_duplicates_explain_why(client, fake, monkeypatch):
    from test_api import fake_search
    v1 = {"title": "Attention is all you need for sequence modelling", "authors": ["A"], "year": 2017, "doi": None,
          "url": "https://arxiv.org/abs/1706.03762v1", "abstract": "Transformers rely on self attention to model tokens.",
          "venue": "arXiv", "source": "arxiv", "is_preprint": True, "citations": None, "pdf_url": None,
          "peer_reviewed": False, "license": None}
    v5 = dict(v1, url="https://arxiv.org/abs/1706.03762v5", title="Attention is all you need (revised)")
    fake_search(monkeypatch, [v1])
    signup(client)
    pid = project(client)
    upload(client, pid, CORAL, "Coral reefs bleach when ocean temperature rises.pdf")
    upload(client, pid, make_pdf(["Different text, same paper."]), "Coral reefs bleach when the ocean temperature rises.pdf")
    from test_api import wait_status
    for paper in (v1, v5):
        fake_search(monkeypatch, [paper])
        run = client.post("/api/v1/research", json={"project_id": pid, "question": "How do transformers model tokens?",
                                                    "providers": ["arxiv"]}).json()
        wait_status(client, run["id"], "awaiting_approval")
        client.post(f"/api/v1/research/{run['id']}/approve", json={"subquestions": []})
        wait_status(client, run["id"], "completed", "failed")
    reasons = {r["title"]: r["duplicate_reason"] for r in client.get(f"/api/v1/projects/{pid}/references").json()["items"]}
    assert reasons["Coral reefs bleach when the ocean temperature rises.pdf"] == "Nearly the same title"
    assert len(reasons) == 3  # v5 of the arXiv paper was recognised by discovery and not added again
    assert client.get(f"/api/v1/projects/{pid}/screening").json()["prisma"]["duplicates"] == 1


def test_duplicate_reasons_for_versions_and_dois():
    from app.db import Document
    from app.main import _duplicates
    doc = lambda i, name, **src: Document(id=i, filename=name, kind="paper", source=src or None)  # noqa: E731
    docs = [doc("a", "Paper one", url="https://arxiv.org/abs/2401.01234v1"), doc("b", "Paper one, revised", doi="10.48550/arXiv.2401.01234"),
            doc("c", "Other", doi="10.1/X"), doc("d", "Other again", doi="10.1/x"), doc("e", "Unrelated")]
    assert _duplicates(docs) == {"b": ("a", "Same arXiv paper (another version)"), "d": ("c", "Same DOI")}
