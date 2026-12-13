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
    assert steps == ["plan", "dispatch", "synthesize", "synthesize", "verify", "contradictions"]  # second: draft outcome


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


def test_subquestions_run_in_parallel_up_to_the_limit(eng, pdf, fake_llm, monkeypatch):
    import threading
    import time

    from ai_engine import config

    monkeypatch.setattr(config, "SUBTASK_CONCURRENCY", 2)
    eng.ingest_document("p", "d", str(pdf))
    running, peak, lock = [0], [0], threading.Lock()

    def discover(q):
        with lock:
            running[0] += 1
            peak[0] = max(peak[0], running[0])
        time.sleep(0.1)
        with lock:
            running[0] -= 1
        return {"doc_ids": [], "titles": [], "counts": {}, "errors": {}}

    events = []
    r = eng.run_research("p", "How does rubisco fix carbon?", subquestions=["a", "b", "c"], discover=discover,
                         on_event=events.append)
    assert peak[0] == 2  # four queries, never more than two at once
    assert sorted(e["query"] for e in events if e["type"] == "search") == sorted(["How does rubisco fix carbon?", "a", "b", "c"])
    assert r["status"] == "completed"


def test_model_call_budget_ends_the_run_as_partial(eng, pdf, fake_llm):
    eng.ingest_document("p", "d", str(pdf))
    # Answer is call 1; the verifier (call 2) is over budget: nothing unchecked is presented as a finding.
    r = eng.run_research("p", "How does rubisco fix carbon?", subquestions=[], budget={"max_model_calls": 1})
    assert r["status"] == "partial" and r["answer"] == "" and "model calls" in r["budget_exhausted"]
    assert r["limitations"][0].startswith("Stopped early") and r["budget"]["model_calls"] == 1
    assert any("not checked before the budget ran out" in x for x in r["limitations"])


def test_search_budget_stops_discovery(eng, pdf, fake_llm):
    eng.ingest_document("p", "d", str(pdf))
    calls = []
    discover = lambda q: calls.append(q) or {"doc_ids": [], "titles": [], "counts": {}, "errors": {}}  # noqa: E731
    r = eng.run_research("p", "How does rubisco fix carbon?", subquestions=["a", "b"], discover=discover,
                         budget={"max_search_calls": 1})
    assert len(calls) == 1 and r["status"] in ("partial", "insufficient_evidence") and "searches" in r["budget_exhausted"]


def test_run_resumes_from_its_checkpoint_after_a_crash(eng, pdf, fake_llm, monkeypatch, tmp_path):
    from ai_engine import config, engine
    from ai_engine.agents import research

    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(engine, "_saver", None)
    eng.ingest_document("p", "d", str(pdf))
    real = research.find_contradictions

    def crash(*a, **k):
        raise ConnectionError("model went away")

    monkeypatch.setattr(research, "find_contradictions", crash)
    import pytest

    with pytest.raises(ConnectionError):
        eng.run_research("p", "How does rubisco fix carbon?", subquestions=["Calvin cycle"], run_id="run-1")
    answers = sum(c["purpose"] == "answer" for c in fake_llm.calls)
    monkeypatch.setattr(research, "find_contradictions", real)
    events = []
    monkeypatch.setattr(engine, "_saver", None)  # a fresh process: reopen the checkpoint file
    r = eng.run_research("p", "ignored on resume", run_id="run-1", resume=True, on_event=events.append)
    assert r["status"] == "completed" and r["question"] == "How does rubisco fix carbon?"
    assert sum(c["purpose"] == "answer" for c in fake_llm.calls) == answers  # nothing before the crash ran again
    assert not any(e["type"] == "search" for e in events)
    assert events[0]["step"] == "resume"


def test_using_every_allowed_model_call_is_reported(eng, pdf, fake_llm):
    eng.ingest_document("p", "d", str(pdf))
    used = eng.run_research("p", "How does rubisco fix carbon?", subquestions=[])["budget"]["model_calls"]
    r = eng.run_research("p", "How does rubisco fix carbon?", subquestions=[], budget={"max_model_calls": used})
    assert r["budget"]["model_calls"] == used and "model calls" in r["budget_exhausted"] and r["status"] == "partial"
