from ai_engine.retrieval.fusion import rrf


def test_rrf_rewards_agreement():
    fused = rrf([["a", "b", "c"], ["b", "a", "d"]], k=60)
    assert {fused[0][0], fused[1][0]} == {"a", "b"}
    assert fused[-1][0] in ("c", "d")
    assert abs(fused[0][1] - (1 / 61 + 1 / 62)) < 1e-12


def test_search_finds_right_page_and_isolates_projects(eng, pdf):
    eng.ingest_document("p1", "d1", str(pdf), "Paper")
    eng.ingest_document("p2", "d2", str(pdf), "Other")
    hits = eng.search("p1", "rubisco carbon dioxide Calvin cycle", k=3)
    assert hits[0]["page"] == 2 and hits[0]["doc_id"] == "d1"
    assert all(h["doc_id"] == "d1" for h in hits)  # project p2 never leaks into p1


def test_doc_filter_reingest_and_delete(eng, pdf, tmp_path):
    note = tmp_path / "n.txt"
    note.write_text("Rubisco is also mentioned in this short note.")
    eng.ingest_document("p", "pdf", str(pdf))
    eng.ingest_document("p", "note", str(note))
    assert {h["doc_id"] for h in eng.search("p", "rubisco", doc_ids=["note"])} == {"note"}
    first = eng.ingest_document("p", "pdf", str(pdf))
    assert first["chunks"] == 3  # re-ingest replaces, no duplicates
    assert sum(h["doc_id"] == "pdf" for h in eng.search("p", "rubisco photosynthesis coral", k=20)) == 3
    eng.delete_document("p", "pdf")
    assert {h["doc_id"] for h in eng.search("p", "rubisco photosynthesis coral", k=20)} == {"note"}
