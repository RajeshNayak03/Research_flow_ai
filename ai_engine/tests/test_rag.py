from ai_engine.rag.citations import claims, strip_invalid


def test_invalid_citations_are_removed():
    text, bad = strip_invalid("A [E1]. B [E9]. C [E2, E7].", {"E1", "E2"})
    assert text == "A [E1]. B . C [E2]."
    assert bad == ["E9", "E7"]


def test_claim_split():
    cs = claims("Plants fix carbon [E1]. Corals bleach [E2, E3].")
    assert [c["evidence_ids"] for c in cs] == [["E1"], ["E2", "E3"]]


def test_answer_cites_exact_page_and_stays_private(eng, pdf, fake_llm):
    eng.ingest_document("p", "d", str(pdf), "Paper")
    r = eng.answer("p", "What does rubisco fix in the Calvin cycle?")
    assert r["status"] == "answered"
    assert r["citations"][0]["page"] == 2 and "rubisco" in r["citations"][0]["text"]
    answer_call = next(c for c in fake_llm.calls if c["purpose"] == "answer")
    assert answer_call["private"] and not answer_call["allow_cloud"]
    assert r["model"]["provider"] == "fake"


def test_fabricated_citation_is_never_returned(eng, pdf, fake_llm):
    eng.ingest_document("p", "d", str(pdf))
    fake_llm.answer_text = "Rubisco fixes nitrogen [E42]."
    r = eng.answer("p", "rubisco")
    assert r["status"] == "uncited" and r["citations"] == [] and r["invalid_citations"] == ["E42"]


def test_no_evidence_means_insufficient(eng, fake_llm):
    r = eng.answer("empty-project", "anything")
    assert r["status"] == "insufficient_evidence"
    assert not any(c["purpose"] == "answer" for c in fake_llm.calls)  # no LLM call without evidence


def test_stream_events(eng, pdf):
    eng.ingest_document("p", "d", str(pdf))
    events = list(eng.answer_stream("p", "rubisco Calvin cycle"))
    assert [e["type"] for e in events] == ["evidence", "model", "delta", "done"]
    assert events[-1]["citations"]
