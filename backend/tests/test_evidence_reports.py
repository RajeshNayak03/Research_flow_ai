"""Phase 3 evidence and reports: contradictions, fact-check mode, comparison table and report export."""
import io
import time
from types import SimpleNamespace

from app import export
from conftest import make_pdf, signup
from test_api import ASK, PAPERS, fake_search, project, upload, wait_status

OTHER = make_pdf(["Transformers do not rely on self attention to model tokens in this study"])


def deep_run(client, pid):
    run = client.post("/api/v1/research", json={"project_id": pid, "question": ASK}).json()
    wait_status(client, run["id"], "awaiting_approval")
    client.post(f"/api/v1/research/{run['id']}/approve", json={"subquestions": []})
    done = wait_status(client, run["id"], "completed", "failed")
    assert done["status"] == "completed", done["error"]
    return done


def ready(client, pid, n):
    for _ in range(200):
        docs = client.get(f"/api/v1/projects/{pid}/documents").json()["items"]
        if len(docs) == n and all(d["status"] == "ready" for d in docs):
            return docs
        time.sleep(0.05)
    raise AssertionError("documents not ready")


def test_contradictions_are_numbered_citations_and_export_in_every_format(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    upload(client, pid, OTHER, "other.pdf")
    ready(client, pid, 2)
    fake.model.contradictions = [{"topic": "self attention", "sides": [
        {"evidence_id": "E1", "position": "relies on it"}, {"evidence_id": "E2", "position": "does not"}]}]
    done = deep_run(client, pid)
    res = done["result"]
    [c] = res["contradictions"]
    ns = [s["citation"] for s in c["sides"]]
    by_n = {x["n"]: x for x in res["citations"]}
    assert len(ns) == 2 and {by_n[n]["filename"] for n in ns} == {"paper.pdf", "other.pdf"}

    url = f"/api/v1/research/{done['id']}/export"
    md = client.get(url, params={"format": "md"})
    assert md.status_code == 200 and "attachment" in md.headers["content-disposition"]
    text = md.text
    assert "## Where sources disagree" in text and "## References (APA)" in text and "[Uploaded document]" in text
    assert "(n.d.)" in text  # uploads have no year: never invented
    ieee = client.get(url, params={"format": "md", "style": "ieee"}).text
    assert "## References (IEEE)" in ieee and "uploaded document" in ieee
    page = client.get(url, params={"format": "html"})
    assert page.headers["content-disposition"].startswith("inline") and "<h2>Findings</h2>" in page.text
    pdf = client.get(url, params={"format": "pdf"}).content
    assert pdf.startswith(b"%PDF")
    import pymupdf
    assert "Where sources disagree" in "".join(p.get_text() for p in pymupdf.open(stream=pdf, filetype="pdf"))
    from docx import Document
    doc = Document(io.BytesIO(client.get(url, params={"format": "docx"}).content))
    assert any(p.text == "References (APA)" for p in doc.paragraphs)
    assert client.get(url, params={"format": "bib"}).text.count("@misc{") == 2
    assert client.get(url, params={"format": "xlsx2"}).status_code == 422
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(client.get(url, params={"format": "xlsx"}).content))
    assert wb.sheetnames == ["Claims", "References"] and wb["References"]["B2"].value in ("paper.pdf", "other.pdf")
    assert wb["Claims"].max_row == len(res["claims"]) + 1
    csv = client.get(url, params={"format": "csv"})
    assert csv.headers["content-type"].startswith("text/csv") and csv.text.lstrip("\ufeff").startswith("Claim,Verdict")
    from pptx import Presentation
    deck = Presentation(io.BytesIO(client.get(url, params={"format": "pptx", "style": "mla"}).content))
    titles = [s.shapes.title.text for s in deck.slides]
    assert "Where sources disagree" in titles and "References (MLA)" in titles

    signup(client, "b@x.com")  # another user can't export it
    assert client.get(url).status_code == 404


def test_export_needs_a_completed_run(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    run = client.post("/api/v1/research", json={"project_id": pid, "question": ASK}).json()
    assert client.get(f"/api/v1/research/{run['id']}/export").status_code == 409


def test_fact_check_runs_without_a_plan_and_labels_the_claim(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    ready(client, pid, 1)
    run = client.post("/api/v1/research", json={"project_id": pid, "question": "Transformers rely on self attention.",
                                                "mode": "fact_check"}).json()
    assert run["status"] == "running" and run["plan"] == []
    done = wait_status(client, run["id"], "completed", "failed")
    res = done["result"]
    assert done["status"] == "completed" and res["verdict"] == "supported"
    assert res["evidence"] and res["evidence"][0]["relation"] == "supports" and res["evidence"][0]["citation"] == 1
    assert res["citations"][0]["filename"] == "paper.pdf" and res["model"]  # the report names the model that judged
    assert not any(c["purpose"] == "plan" for c in fake.model.calls)
    assert all(c["private"] for c in fake.model.calls if c["purpose"] == "verify")  # uploads stay local
    text = client.get(f"/api/v1/research/{run['id']}/export").text
    assert "## Verdict" in text and "Supported." in text and "supports:" in text


def test_comparison_table_extracts_cited_values(client, fake):
    signup(client)
    pid = project(client)
    upload(client, pid)
    ready(client, pid, 1)
    fake.model.extraction = {"method": {"value": "Self attention over tokens", "evidence_id": "E1"},
                             "sample_size": {"value": "5000 tokens", "evidence_id": "E1"}}  # number not in passage
    assert client.post(f"/api/v1/projects/{pid}/evidence-table", json={}).json() == {"started": 1}
    for _ in range(200):
        [row] = client.get(f"/api/v1/projects/{pid}/evidence-table").json()["items"]
        if row["extraction"]["status"] != "running":
            break
        time.sleep(0.05)
    f = row["extraction"]["fields"]
    assert row["extraction"]["status"] == "done" and f["method"]["value"] == "Self attention over tokens"
    assert f["method"]["evidence"]["page"] == 2 and f["sample_size"] is None and f["dataset"] is None
    assert client.post(f"/api/v1/projects/{pid}/evidence-table", json={}).json() == {"started": 0}  # already done
    signup(client, "b@x.com")
    assert client.get(f"/api/v1/projects/{pid}/evidence-table").status_code == 404


def test_reference_styles_use_real_metadata_only():
    paper = SimpleNamespace(filename="Attention is all you need", kind="paper", source={
        "authors": ["Ashish Vaswani", "Noam Shazeer", "Niki Parmar"], "year": 2017, "venue": "NeurIPS",
        "doi": "10.5555/attn", "url": None, "is_preprint": False})
    c = {"n": 1, "document_id": "d", "filename": "x", "page": 3}
    assert export.reference(c, paper, "apa") == ("1. Vaswani, A., Shazeer, N., & Parmar, N. (2017). Attention is all you "
                                                 "need. NeurIPS. https://doi.org/10.5555/attn (p. 3)")
    assert export.reference(c, paper, "ieee") == ("[1] A. Vaswani, N. Shazeer, and N. Parmar, “Attention is all you "
                                                  "need,” NeurIPS, 2017, p. 3. doi: 10.5555/attn.")
    assert export.reference(c, paper, "mla") == ("1. Vaswani, Ashish, et al. “Attention is all you need.” NeurIPS, 2017. "
                                                 "https://doi.org/10.5555/attn. (p. 3)")
    assert export.reference(c, paper, "harvard") == ("1. Vaswani, A., Shazeer, N. and Parmar, N. (2017) ‘Attention is all you need’, NeurIPS. "
                                                     "Available at: https://doi.org/10.5555/attn. (p. 3)")
    assert export.reference(c, paper, "chicago") == ("1. Vaswani, Ashish, Noam Shazeer, and Niki Parmar. 2017. “Attention is all "
                                                     "you need.” NeurIPS. https://doi.org/10.5555/attn. (p. 3)")
    two = SimpleNamespace(filename="T", kind="paper", source={"authors": ["Ada Lovelace", "Alan Turing"], "year": None})
    assert export.reference(c | {"page": None, "n": None}, two, "mla") == "Lovelace, Ada, and Alan Turing. “T.”"
    assert export.reference(c | {"page": None, "n": None}, two, "harvard") == "Lovelace, A. and Turing, A. (no date) ‘T’,"
    bib = export.bibtex([c], {"d": paper})
    assert bib.startswith("@article{vaswani2017attention,") and "doi = {10.5555/attn}" in bib
    web = SimpleNamespace(filename="RAG and hallucination in large ...", kind="web", source={
        "url": "https://x.org/paper_files/a_b.pdf", "authors": [], "year": None})
    assert export.reference(c | {"page": None, "n": None}, web, "apa").startswith("RAG and hallucination in large ... (n.d.).")
    assert "url = {https://x.org/paper_files/a_b.pdf}" in export.bibtex([c], {"d": web})
    odd = SimpleNamespace(filename="R&D 50% {costs}", kind="pdf", source=None)
    assert "title = {R\\&D 50\\% costs}" in export.bibtex([c], {"d": odd})
    assert "TY  - GEN" in export.ris([c], {"d": odd})


def test_reference_library_lists_sources_with_gaps_citations_and_duplicates(client, fake, monkeypatch):
    fake_search(monkeypatch, PAPERS[:1])
    signup(client)
    pid = project(client)
    upload(client, pid)
    run = client.post("/api/v1/research", json={"project_id": pid, "question": ASK, "mode": "academic"}).json()
    wait_status(client, run["id"], "awaiting_approval")
    client.post(f"/api/v1/research/{run['id']}/approve", json={"subquestions": []})
    assert wait_status(client, run["id"], "completed", "failed")["status"] == "completed"
    # The same paper uploaded as a file named after it: flagged as a possible duplicate.
    upload(client, pid, make_pdf(["Self attention notes"]), "Self attention in transformers explained.pdf")
    ready(client, pid, 3)
    items = client.get(f"/api/v1/projects/{pid}/references").json()["items"]
    by_title = {i["title"]: i for i in items}
    paper = next(i for i in items if i["kind"] == "paper")
    assert paper["reference"].startswith("Vaswani, A. (2017). Self attention in transformers explained. NeurIPS.")
    assert paper["missing"] == [] and sum(i["cited_in"] for i in items) >= 1
    upload_row = by_title["paper.pdf"]
    assert upload_row["missing"] == ["authors", "year", "DOI or link"] and "(n.d.)" in upload_row["reference"]
    assert [i["duplicate_of"] for i in items].count(paper["document_id"]) == 1
    ieee = client.get(f"/api/v1/projects/{pid}/references", params={"style": "ieee"}).json()["items"]
    assert any(i["reference"].startswith("A. Vaswani, “Self attention") for i in ieee)
    bib = client.get(f"/api/v1/projects/{pid}/references/export").text
    assert bib.count("@") == 3 and "doi = {10.1/attn}" in bib
    assert "TY  - " in client.get(f"/api/v1/projects/{pid}/references/export", params={"format": "ris"}).text
    signup(client, "b@x.com")
    assert client.get(f"/api/v1/projects/{pid}/references").status_code == 404


def test_report_lists_a_source_once_and_points_later_passages_back():
    from datetime import datetime
    run = SimpleNamespace(question="Q?", created_at=datetime(2026, 12, 11), plan=[], options={"mode": "deep"},
                          result={"model": "m", "answer": "A [1]. B [2].", "citations": [
                              {"n": 1, "document_id": "d", "filename": "f.pdf", "page": 1},
                              {"n": 2, "document_id": "d", "filename": "f.pdf", "page": 6}]})
    doc = SimpleNamespace(filename="f.pdf", kind="pdf", source=None)
    md = export.markdown(export.blocks(run, {"d": doc}, "apa"))
    assert md.count("f.pdf. (n.d.). [Uploaded document]. (p. 1)") == 1 and "2. See [1], p. 6." in md
    assert "[2] See [1], p. 6." in export.markdown(export.blocks(run, {"d": doc}, "ieee"))
