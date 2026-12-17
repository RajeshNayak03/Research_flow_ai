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


def test_gateway_adapter_reads_real_completion(monkeypatch):
    """Uses llm_gateway's real Completion type, so a renamed field breaks this test, not the first real run."""
    import llm_gateway
    from llm_gateway import Completion
    from ai_engine import llm

    monkeypatch.setattr(llm_gateway, "complete_with_meta",
                        lambda messages, **kw: Completion("ok [E1]", "local", "ollama/qwen2.5:7b", True, "Gemini unavailable"))
    text, meta = llm._gateway([{"role": "user", "content": "q"}], purpose="answer", private=True)
    assert text == "ok [E1]"
    assert meta == {"provider": "local", "model": "ollama/qwen2.5:7b", "fallback": True, "fallback_reason": "Gemini unavailable"}


def test_follow_up_is_rewritten_from_history_and_stays_local(eng, pdf, fake_llm):
    eng.ingest_document("p", "d", str(pdf))
    fake_llm.standalone = "Which enzyme fixes carbon dioxide in the Calvin cycle?"
    history = [{"role": "user", "content": "What does the paper say about photosynthesis?"},
               {"role": "assistant", "content": "It converts light into chemical energy [1]."}]
    events = list(eng.answer_stream("p", "and which enzyme does it?", history=history))
    assert events[0] == {"type": "standalone", "question": fake_llm.standalone}
    call = next(c for c in fake_llm.calls if "prompt" in c)
    assert call["private"] and "converts light" in call["prompt"]  # earlier answers quote documents: local only
    done = events[-1]
    assert done["standalone"] == fake_llm.standalone and done["citations"][0]["page"] == 2  # searched the rewrite


def test_no_history_means_no_rewrite_call(eng, pdf, fake_llm):
    eng.ingest_document("p", "d", str(pdf))
    events = list(eng.answer_stream("p", "Which enzyme fixes carbon?"))
    assert events[0]["type"] == "evidence" and events[-1]["standalone"] is None
    assert not any("prompt" in c for c in fake_llm.calls)


def test_hyde_passage_is_an_extra_search_query_only_when_enabled(monkeypatch):
    from ai_engine.rag import rewrite
    replies = {"rewrite": '{"queries": ["q2"]}', "hyde": '{"passage": "Transformers use self attention."}'}
    monkeypatch.setattr(rewrite, "complete", lambda msgs, **kw: (replies["hyde" if "hypothetical" in msgs[0]["content"]
                                                                       or "paragraph" in msgs[0]["content"] else "rewrite"], {}))
    assert rewrite.rewrite_query("What do transformers use?", hyde=False) == ["What do transformers use?", "q2"]
    assert rewrite.rewrite_query("What do transformers use?", hyde=True) == ["What do transformers use?", "q2",
                                                                            "Transformers use self attention."]


def test_prompts_are_versioned_files():
    from ai_engine import prompts
    from ai_engine.rag.answer import INSUFFICIENT, SYSTEM

    assert len(prompts.versions()) >= 15 and len(prompts.VERSION) == 10
    assert INSUFFICIENT in SYSTEM and not SYSTEM.endswith("\n")
