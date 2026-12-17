"""Source credibility, independence and report editing with re-verification (workflow §15, §20)."""
from types import SimpleNamespace

from app import quality
from conftest import signup
from test_api import project, upload
from test_evidence_reports import OTHER, deep_run, ready

TEXT = "Transformers rely on self attention to model tokens and reached 91 percent accuracy on the benchmark"


def doc(kind="pdf", **src):
    return SimpleNamespace(kind=kind, source=src or None, integrity=None)


def cite(n, did, passage=TEXT, filename="a.pdf", score=None):
    return {"n": n, "document_id": did, "filename": filename, "passage": passage, "score": score}


def test_credibility_matches_the_workflow_example_and_retractions_score_zero_authority():
    assert quality.combine({"authority": 85, "relevance": 90, "methodology": 75, "freshness": 80, "corroboration": 70}) == 81
    retracted = SimpleNamespace(kind="paper", source={"peer_reviewed": True}, integrity={"updates": [{"kind": "retraction"}]})
    assert quality._authority(retracted) == 0 and quality._authority(doc("paper", peer_reviewed=True)) == 85


def test_copies_of_one_source_count_once():
    docs = {"a": doc("paper", doi="10.1/x"), "b": doc("web", doi="10.1/X"), "c": doc(), "d": doc()}
    cites = [cite(1, "a"), cite(2, "b", "Something unrelated about birds and their migration routes across the sea"),
             cite(3, "c", TEXT + " in 2020", "copy.pdf"), cite(4, "d", "Recurrent networks process tokens one after another in order", "rnn.pdf")]
    g = quality.groups(cites, docs)
    assert g[1] == g[2] == g[3] and g[4] != g[1]  # same DOI; copied text
    claims = [{"text": "x", "citations": [1, 2, 3]}, {"text": "y", "citations": [1, 4]}]
    notes = quality.assess(cites, claims, docs, year_now=2026)
    assert [c["independent_sources"] for c in claims] == [1, 2]
    assert len(notes) == 1 and "repeat one original" in notes[0]
    assert cites[0]["credibility"]["parts"]["corroboration"] == 70 and cites[0]["credibility"]["parts"]["methodology"] == 75


def test_edit_marks_the_claim_unchecked_until_reverified_and_keeps_versions(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    upload(client, pid, OTHER, "other.pdf")
    ready(client, pid, 2)
    done = deep_run(client, pid)
    rid, res = done["id"], done["result"]
    assert all("credibility" in c for c in res["citations"]) and "independent_sources" in res["claims"][0]

    r = client.patch(f"/api/v1/research/{rid}/claims/0", json={"text": "Edited finding [1] and an invented one [99]."})
    assert r.status_code == 200
    out = r.json()["result"]
    c0 = out["claims"][0]
    assert c0["verdict"] == "edited" and c0["citations"] == [1] and "[99]" not in c0["text"]
    assert out["status"] == "partial" and any(l.startswith("Edited by you") for l in out["limitations"])
    assert "Edited finding [1]" in out["answer"]
    assert client.get(f"/api/v1/research/{rid}/versions").json()["current"] == 2

    fake.model.verdict = "supported"
    again = client.post(f"/api/v1/research/{rid}/reverify").json()["result"]
    assert again["claims"][0]["verdict"] == "supported" and not any(l.startswith("Edited by you") for l in again["limitations"])
    assert again["claims"][0]["stances"] == [] or again["claims"][0]["stances"][0]["citation"] == 1

    v = client.get(f"/api/v1/research/{rid}/versions").json()
    assert [x["version"] for x in v["items"]] == [1, 2] and v["current"] == 3
    back = client.post(f"/api/v1/research/{rid}/versions/1/restore").json()["result"]
    assert back["answer"] == res["answer"]
    assert client.patch(f"/api/v1/research/{rid}/claims/50", json={"text": "x"}).status_code == 404
