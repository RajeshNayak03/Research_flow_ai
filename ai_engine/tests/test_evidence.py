from ai_engine.agents.evidence import extract_paper, fact_check, find_contradictions, label_from

EV = [{"evidence_id": "E1", "doc_id": "a", "title": "A", "page": 1, "text": "Accuracy was 91% on the test set."},
      {"evidence_id": "E2", "doc_id": "b", "title": "B", "page": 3, "text": "Accuracy was only 70% in our replication."},
      {"evidence_id": "E3", "doc_id": "a", "title": "A", "page": 2, "text": "We used 500 images."}]


def test_label_rules():
    assert label_from(["supports", "neutral"]) == "supported"
    assert label_from(["contradicts"]) == "contradicted"
    assert label_from(["supports", "contradicts"]) == "mixed"
    assert label_from(["neutral"]) == label_from([]) == "insufficient"


def test_contradictions_need_two_sources_and_known_ids(fake_llm):
    fake_llm.contradictions = [
        {"topic": "accuracy", "sides": [{"evidence_id": "E1", "position": "91%"}, {"evidence_id": "E2", "position": "70%"}]},
        {"topic": "same source", "sides": [{"evidence_id": "E1"}, {"evidence_id": "E3"}]},  # one document: dropped
        {"topic": "made up", "sides": [{"evidence_id": "E1"}, {"evidence_id": "E9"}]},  # unknown id: dropped
    ]
    out = find_contradictions("How accurate is it?", EV)
    assert [c["topic"] for c in out] == ["accuracy"] and [s["evidence_id"] for s in out[0]["sides"]] == ["E1", "E2"]
    assert find_contradictions("q", [EV[0], EV[2]]) == [] and len(fake_llm.calls) == 1  # one document: no model call


def test_fact_check_number_guard_and_mixed(fake_llm):
    r = fact_check("Accuracy was 91%.", EV[:2])
    # The model said both support, but 91% is not in E2, so E2 is neutral and the claim is supported.
    assert r["verdict"] == "supported" and [l["relation"] for l in r["evidence"]] == ["supports", "neutral"]
    fake_llm.relation = "contradicts"
    assert fact_check("Accuracy was high.", EV[:2])["verdict"] == "contradicted"
    assert fact_check("anything", [])["verdict"] == "insufficient"


def test_fact_check_says_when_verifier_failed(fake_llm, monkeypatch):
    monkeypatch.setattr(fake_llm, "relation", "bogus")  # invalid relation -> treated as neutral
    assert fact_check("Accuracy was high.", EV[:1])["verdict"] == "insufficient"


def test_extraction_keeps_only_cited_values_with_matching_numbers(fake_llm):
    fake_llm.extraction = {"method": {"value": "Replication study", "evidence_id": "E2"},
                           "sample_size": {"value": "600 images", "evidence_id": "E3"},  # number not in E3
                           "dataset": {"value": "ImageNet", "evidence_id": "E7"},  # unknown passage
                           "results": {"value": "91% accuracy", "evidence_id": "E1"}}
    row = extract_paper("A", EV)
    assert row["method"] == {"value": "Replication study", "evidence_id": "E2"}
    assert row["results"]["evidence_id"] == "E1"
    assert row["sample_size"] is None and row["dataset"] is None and row["limitations"] is None
