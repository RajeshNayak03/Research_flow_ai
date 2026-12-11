from ai_engine.agents.verify import verify_claims


def test_number_mismatch_is_unsupported(fake_llm):
    ev = {"E1": {"text": "The trial enrolled 120 patients."}}
    out = verify_claims([{"text": "The trial enrolled 150 patients [E1].", "evidence_ids": ["E1"]},
                         {"text": "No citation here.", "evidence_ids": []}], ev)
    assert [c["verdict"] for c in out] == ["unsupported", "unsupported"]
    assert not fake_llm.calls  # deterministic checks settle these without a model call


def test_research_completes_with_verified_claims(eng, pdf):
    eng.ingest_document("p", "d", str(pdf))
    events = []
    r = eng.run_research("p", "How does rubisco fix carbon?", on_event=events.append)
    assert r["status"] == "completed" and r["citations"] and r["loops"] == 0
    steps = [e.get("step") for e in events if e["type"] == "status"]
    assert steps == ["plan", "retrieve", "synthesize", "synthesize", "verify", "contradictions"]  # second: draft outcome


def test_research_loop_is_bounded_and_drops_unsupported(eng, pdf, fake_llm):
    eng.ingest_document("p", "d", str(pdf))
    fake_llm.verdict = "unsupported"
    r = eng.run_research("p", "How does rubisco fix carbon?", max_loops=2)
    assert r["loops"] == 2 and r["status"] == "partial"
    assert r["answer"] == "" and r["citations"] == [] and r["limitations"]


def test_approved_plan_skips_planner_and_is_searched(eng, pdf, fake_llm):
    eng.ingest_document("p", "d", str(pdf))
    events = []
    eng.run_research("p", "How does rubisco fix carbon?", on_event=events.append, subquestions=["Calvin cycle enzyme"])
    assert not any(c["purpose"] == "plan" for c in fake_llm.calls)
    assert [e["query"] for e in events if e["type"] == "search"][:2] == ["How does rubisco fix carbon?", "Calvin cycle enzyme"]


def test_cancel_stops_between_steps(eng, pdf, fake_llm):
    import threading

    import pytest

    eng.ingest_document("p", "d", str(pdf))
    cancel = threading.Event()
    stop_after_plan = lambda e: e["type"] == "plan" and cancel.set()
    with pytest.raises(eng.Cancelled):
        eng.run_research("p", "How does rubisco fix carbon?", on_event=stop_after_plan, cancel=cancel)
    assert not any(c["purpose"] == "answer" for c in fake_llm.calls)


def test_contradictions_are_cited_in_the_report(eng, pdf, fake_llm, tmp_path):
    eng.ingest_document("p", "d", str(pdf))
    other = tmp_path / "other.txt"
    other.write_text("Rubisco does not fix carbon dioxide in the Calvin cycle according to this source.")
    eng.ingest_document("p", "d2", str(other))
    fake_llm.contradictions = [{"topic": "rubisco", "sides": [{"evidence_id": "E1", "position": "fixes"},
                                                              {"evidence_id": "E2", "position": "does not"}]}]
    r = eng.run_research("p", "How does rubisco fix carbon dioxide?")
    assert len(r["contradictions"]) == 1
    cited = {c["evidence_id"] for c in r["citations"]}
    assert {"E1", "E2"} <= cited and len({c["doc_id"] for c in r["citations"]}) == 2


def test_fact_check_mode_labels_claim(eng, pdf, fake_llm):
    eng.ingest_document("p", "d", str(pdf))
    r = eng.check_fact("p", "Rubisco fixes carbon dioxide during the Calvin cycle.")
    assert r["verdict"] == "supported" and r["citations"] and all(e["relation"] == "supports" for e in r["evidence"])
    fake_llm.relation = "neutral"
    r = eng.check_fact("p", "Rubisco fixes carbon dioxide during the Calvin cycle.")
    assert r["verdict"] == "insufficient" and r["citations"] == [] and r["limitations"]


def test_extract_paper_returns_passage_for_each_value(eng, pdf, fake_llm):
    eng.ingest_document("p", "d", str(pdf))
    fake_llm.extraction = {"results": {"value": "Rubisco fixes carbon", "evidence_id": "E1"}}
    row = eng.extract_paper("p", "d", "paper.pdf")
    assert row["results"]["value"] == "Rubisco fixes carbon" and row["results"]["evidence"]["doc_id"] == "d"
    assert row["method"] is None
