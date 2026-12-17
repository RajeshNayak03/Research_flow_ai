import json

from ai_engine import llm
from ai_engine.agents.review import cluster, gaps, screen, themes
from ai_engine.agents.verify import verify_claims

EV = [{"evidence_id": f"E{i}", "doc_id": d, "title": d.upper(), "page": 1, "text": t} for i, (d, t) in enumerate([
    ("a", "Coral reefs bleach when ocean temperature rises."), ("b", "Warmer oceans cause coral bleaching events."),
    ("a", "Rubisco fixes carbon in the Calvin cycle."), ("c", "The Calvin cycle uses rubisco to fix carbon."),
    ("d", "Only one source talks about volcanoes erupting.")], start=1)]
VEC = [[1, 0, 0], [0.9, 0.1, 0], [0, 1, 0], [0.1, 0.9, 0], [0, 0, 1]]


def test_cluster_groups_similar_vectors_deterministically():
    a = cluster(VEC, 3)
    assert a[0] == a[1] and a[2] == a[3] and len({a[0], a[2], a[4]}) == 3
    assert cluster(VEC, 3) == a


def test_themes_need_two_sources_and_keep_only_in_group_citations(fake_llm, monkeypatch):
    from ai_engine.agents import review
    monkeypatch.setattr(review, "cluster", lambda v, k: [0, 0, 1, 1, 2])  # the volcano passage is alone
    fake_llm.review["themes"] = {"themes": [
        {"group": 1, "name": "Coral bleaching", "summary": "Heat bleaches corals [E1][E2], unlike [E3]."},
        {"group": 2, "name": "Carbon fixation", "summary": "Made-up claim [E9]."}]}
    got = themes(EV, VEC)
    assert [t["evidence_ids"] for t in got] == [["E1", "E2"], ["E3", "E4"]]  # the one-source group is left out
    assert got[0]["name"] == "Coral bleaching" and "[E3]" not in got[0]["summary"] and "[E1]" in got[0]["summary"]
    assert got[1]["summary"] == ""  # its only citation was outside the group
    assert themes(EV[:1], VEC[:1]) == []


def test_few_passages_make_one_theme_not_singletons(fake_llm):
    got = themes(EV[:2], VEC[:2])  # two sources, one passage each: one shared theme, not two lone ones
    assert [t["evidence_ids"] for t in got] == [["E1", "E2"]] and got[0]["name"] == "Theme 1"


def test_gaps_must_point_at_real_themes(fake_llm):
    fake_llm.review["gaps"] = {"gaps": [{"gap": "No field studies.", "why": "both lab", "themes": [1]},
                                        {"gap": "Invented.", "themes": [7]}, {"gap": "", "themes": [1]}]}
    got = gaps([{"name": "T", "summary": "s"}], 3)
    assert got == [{"gap": "No field studies.", "why": "both lab", "themes": [1]}]


def test_screening_checks_criterion_and_passage(fake_llm):
    inc, exc = ["Studies of coral reefs"], ["Lab-only studies"]
    fake_llm.review["screen"] = {"decision": "exclude", "criterion": "lab-only studies", "reason": "lab", "evidence_id": "E1"}
    assert screen("A", EV[:2], inc, exc)["decision"] == "exclude"
    fake_llm.review["screen"] = {"decision": "exclude", "criterion": "too old", "reason": "x", "evidence_id": "E1"}
    assert screen("A", EV[:2], inc, exc)["decision"] == "unsure"  # not one of the given criteria
    fake_llm.review["screen"] = {"decision": "include", "reason": "fits", "evidence_id": "E8"}
    assert screen("A", EV[:2], inc, exc)["decision"] == "unsure"  # cites a passage it wasn't shown
    fake_llm.review["screen"] = {"decision": "include", "reason": "fits", "evidence_id": "E2"}
    assert screen("A", EV[:2], inc, exc) == {"decision": "include", "criterion": "", "reason": "fits", "evidence_id": "E2"}
    assert all(c["private"] for c in fake_llm.calls)


def test_verify_returns_per_passage_stances():
    ev = {"E1": {"text": "Accuracy was 91%."}, "E2": {"text": "Accuracy was 70%."}}
    llm.set_llm(lambda m, **k: (json.dumps({"verdicts": [{"claim": 1, "verdict": "partial", "reason": "r",
                                                          "stances": {"E1": "supports", "E2": "supports", "E5": "supports"}}]}), {}))
    try:
        (c,) = verify_claims([{"text": "Accuracy was 91% [E1, E2].", "evidence_ids": ["E1", "E2"]}], ev)
    finally:
        llm.set_llm(None)
    assert c["stances"] == {"E1": "supports", "E2": "neutral"}  # E2 lacks the 91%, E5 wasn't cited


def test_review_and_screening_through_the_engine(eng, fake_llm, pdf, tmp_path):
    import pymupdf as fitz
    other = tmp_path / "other.pdf"
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "Results. Coral reefs bleach when ocean temperature rises in summer.")
    doc.save(other)
    eng.ingest_document("p", "d1", str(pdf), "One")
    eng.ingest_document("p", "d2", str(other), "Two")
    out = eng.review_themes("p", ["d1", "d2"])
    assert out["sources"] == 2 and all(t["evidence_ids"] for t in out["themes"])
    assert {e["evidence_id"] for e in out["evidence"]} == {i for t in out["themes"] for i in t["evidence_ids"]}
    fake_llm.review["screen"] = {"decision": "include", "reason": "fits", "evidence_id": "E1"}
    s = eng.screen_document("p", "d2", "Two", ["coral"], [])
    assert s["decision"] == "include" and s["evidence"]["doc_id"] == "d2"


def test_screening_accepts_a_failed_inclusion_criterion(fake_llm):
    inc, exc = ["Studies of coral reefs"], ["Lab-only studies"]
    fake_llm.review["screen"] = {"decision": "exclude", "criterion": "Studies of coral reefs", "reason": "about rubisco",
                                 "evidence_id": "E1"}
    got = screen("A", EV[:2], inc, exc)
    assert got["decision"] == "exclude" and got["criterion"] == "Studies of coral reefs"


def test_theme_replies_with_loose_group_numbers_and_citations_are_read(fake_llm, monkeypatch):
    from ai_engine.agents import review
    monkeypatch.setattr(review, "cluster", lambda v, k: [0, 0, 1, 1, 2])
    fake_llm.review["themes"] = {"themes": [
        {"group": "Group 1", "name": "Coral bleaching", "summary": "Heat bleaches corals (E1, E2)."},
        {"group": "2", "name": "Carbon fixation", "summary": "Rubisco fixes carbon [E3-E4]."}]}
    got = themes(EV, VEC)
    assert [t["name"] for t in got] == ["Coral bleaching", "Carbon fixation"]
    assert got[0]["summary"] == "Heat bleaches corals [E1, E2]." and got[1]["summary"] == "Rubisco fixes carbon [E3, E4]."
