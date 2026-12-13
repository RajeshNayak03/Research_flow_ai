from ai_engine import routing
from ai_engine.ingestion import Page, chunk_code


def test_router_uses_the_model_and_records_its_reason(fake_llm):
    fake_llm.route = {"mode": "comparative", "reason": "Two methods are compared.", "assumptions": ["recent work only"]}
    r = routing.route("RAG or fine-tuning for clinical notes?", has_documents=True)
    assert (r["mode"], r["by"], r["assumptions"]) == ("comparative", "model", ["recent work only"])
    assert fake_llm.calls[-1]["private"] is False  # only the question is sent


def test_router_falls_back_to_rules_without_a_model(fake_llm):
    assert routing.route("Compare BM25 versus dense retrieval", True)["mode"] == "comparative"
    assert routing.route("Is it true that coffee causes cancer?", True)["mode"] == "fact_check"
    assert routing.route("How do I call the Qdrant python API to filter by payload?", True)["mode"] == "technical"
    assert routing.route("What do recent papers say about sleep and memory?", True)["mode"] == "academic"
    assert routing.route("What is RAG?", True)["by"] == "rules"


def test_document_only_is_never_chosen_without_documents(fake_llm):
    fake_llm.route = {"mode": "document", "reason": "Asks about the uploaded report."}
    r = routing.route("What does the uploaded report conclude?", has_documents=False)
    assert r["mode"] == "quick" and "No documents" in r["assumptions"][-1]


def test_code_chunks_keep_functions_whole():
    src = "import os\n\n" + "".join(f"def f{i}():\n    return {i}\n\n" for i in range(3)) + "class K:\n    x = 1\n"
    chunks = chunk_code([Page(1, src)], size=8)
    assert all(src[c.char_start:c.char_end] == c.text for c in chunks)
    assert not any(c.text.startswith("    ") for c in chunks)  # never cut inside a body
    assert any(c.text.startswith("class K") for c in chunks)


def test_comparative_run_returns_a_verified_cited_table(eng, fake_llm):
    eng.ingest_pages("p", "d1", "Doc", [Page(1, "Method A is fast on retrieval benchmarks."), Page(2, "Method B is slow.")])
    r = eng.run_research("p", "Compare method A and method B on speed", subquestions=[], mode="comparative")
    table = r["comparison"]
    assert table["items"] == ["A", "B"] and len(table["cells"]) == 1  # the cell citing invented E99 was dropped
    cell = table["cells"][0]
    assert cell["verdict"] == "supported" and cell["evidence_ids"]
    assert set(cell["evidence_ids"]) <= {c["evidence_id"] for c in r["citations"]}  # its passage is in the citations


def test_technical_mode_adds_its_rules_to_the_answer_prompt(eng, fake_llm, monkeypatch):
    from ai_engine.rag import answer

    seen = []
    real = answer.complete
    monkeypatch.setattr(answer, "complete", lambda m, **k: seen.append(m[0]["content"]) or real(m, **k))
    eng.ingest_pages("p", "d1", "api.py", [Page(1, "def search(query, limit=10): returns hits from the index")])
    eng.run_research("p", "How does search() limit results?", subquestions=[], mode="technical")
    assert any("Keep exact identifiers" in s for s in seen)


def test_comparison_cells_the_verifier_could_not_check_are_dropped(eng, fake_llm):
    eng.ingest_pages("p", "d1", "Doc", [Page(1, "Method A is fast on retrieval benchmarks."), Page(2, "Method B is slow.")])
    fake_llm.verdict = "no idea"  # not a verdict: the claim comes back "unverified"
    r = eng.run_research("p", "Compare method A and method B on speed", subquestions=[], mode="comparative")
    assert r["comparison"] is None or all(c["verdict"] in ("supported", "partial") for c in r["comparison"]["cells"])
