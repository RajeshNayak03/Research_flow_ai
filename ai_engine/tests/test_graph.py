from ai_engine.agents import graph as kg
from ai_engine.ingestion import Page


def test_keys_merge_spelling_variants():
    assert kg.key("The Transformers") == kg.key("transformer") == "transformer"
    assert kg.key("BM-25.") == kg.key("bm-25")
    assert kg.key("class") == "class"  # "ss" endings aren't plurals


def test_graph_keeps_only_grounded_relations_with_their_passage(eng, fake_llm):
    eng.ingest_pages("p", "d1", "Doc", [Page(1, "Rubisco fixes carbon dioxide in the Calvin cycle."),
                                        Page(2, "Coral reefs bleach when ocean temperature rises.")])
    fake_llm.graph = {"entities": [{"name": "Rubisco", "type": "concept"}, {"name": "Calvin cycle", "type": "concept"},
                                   {"name": "coral reefs", "type": "concept"}, {"name": "ocean temperature", "type": "metric"}],
                      "relations": [{"source": "Rubisco", "target": "Calvin cycle", "label": "acts in", "passage": "P1"},
                                    {"source": "Rubisco", "target": "coral reefs", "label": "causes", "passage": "P1"},  # not in P1
                                    {"source": "coral reefs", "target": "ocean temperature", "label": "bleach with", "passage": "P9"},  # no such passage
                                    {"source": "Coral reefs", "target": "ocean temperature", "label": "bleach when rises", "passage": "P2"}]}
    progress = []
    g = eng.build_knowledge_graph("p", on_progress=lambda done, total: progress.append((done, total)))
    assert [(r["source"], r["label"], r["target"]) for r in g["relations"]] == [
        ("rubisco", "acts in", "calvin cycle"), ("coral reef", "bleach when rises", "ocean temperature")]
    assert g["relations"][0]["passage"]["page"] == 1 and "Calvin" in g["relations"][0]["passage"]["text"]
    assert {e["key"] for e in g["entities"]} == {"rubisco", "calvin cycle", "coral reef", "ocean temperature"}
    assert progress[-1] == (2, 2)
    assert all(c["private"] for c in fake_llm.calls if c["purpose"] == "verify")


def test_graph_lookup_adds_passages_to_retrieval(eng, fake_llm):
    eng.ingest_pages("p", "d1", "Doc", [Page(1, "Enzyme X speeds up the reaction."), Page(2, "Unrelated words about weather.")])
    pid = eng._engine()[0].passages("p")[1]["id"]  # page 2: no word overlap with the query
    assert kg.lookup("what does enzyme x do?", {"enzyme x": [pid]}) == [pid]
    from ai_engine.retrieval.hybrid import hybrid_search

    store, reranker = eng._engine()
    plain = hybrid_search(store, reranker, "p", ["what does enzyme x do"], rerank=False)
    boosted = hybrid_search(store, reranker, "p", ["what does enzyme x do"], rerank=False, graph=lambda q: [pid])
    assert pid in {p["id"] for p in boosted}
    assert [p["id"] for p in boosted].index(pid) <= ([p["id"] for p in plain].index(pid) if pid in {p["id"] for p in plain} else 99)


def test_failed_model_calls_are_counted_not_hidden():
    from ai_engine import llm
    from ai_engine.agents import graph

    def broken(messages, **kw):
        raise TimeoutError("model busy")
    llm.set_llm(broken)
    try:
        stats = {}
        ents, rels = graph.extract([{"id": "c1", "text": "Rubisco fixes carbon."}] * 5, stats=stats)
        assert (ents, rels) == ([], []) and stats == {"batches": 2, "failed_batches": 2}
    finally:
        llm.set_llm(None)
