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
    assert steps == ["plan", "retrieve", "synthesize", "synthesize", "verify"]  # second: draft outcome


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
