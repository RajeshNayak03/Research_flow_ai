import pytest

from ai_engine.ingestion import IngestError, Page, chunk_pages, parse


def test_pdf_keeps_page_numbers(pdf):
    pages = parse(pdf)
    assert [p.number for p in pages] == [1, 2, 3]
    assert "rubisco" in pages[1].text


def test_chunks_stay_in_page_with_exact_offsets():
    text = " ".join(f"w{i}" for i in range(25))
    chunks = chunk_pages([Page(4, text)], size=10, overlap=3)
    assert all(c.page == 4 for c in chunks)
    assert all(text[c.char_start:c.char_end] == c.text for c in chunks)
    assert chunks[1].text.split()[0] == "w7"  # overlap of 3 words
    assert chunks[-1].text.endswith("w24")


def test_rejects_unsupported_and_empty(tmp_path):
    (tmp_path / "a.exe").write_bytes(b"x")
    (tmp_path / "b.txt").write_text("   ")
    with pytest.raises(IngestError, match="Unsupported"):
        parse(tmp_path / "a.exe")
    with pytest.raises(IngestError, match="No extractable text"):
        parse(tmp_path / "b.txt")


def test_corrupt_pdf_is_a_clean_error(tmp_path):
    (tmp_path / "bad.pdf").write_bytes(b"not a pdf")
    with pytest.raises(IngestError):
        parse(tmp_path / "bad.pdf")


def test_docx(tmp_path):
    import docx

    d = docx.Document()
    d.add_paragraph("Glaciers retreat as summers warm.")
    d.save(tmp_path / "x.docx")
    assert "Glaciers" in parse(tmp_path / "x.docx")[0].text


def _scanned_pdf(path, text):
    """A PDF whose only page is a picture of `text`: no text layer, like a scanner's output."""
    import pymupdf as fitz

    src = fitz.open()
    src.new_page().insert_text((72, 100), text, fontsize=16)
    pix = src[0].get_pixmap(dpi=200)
    doc = fitz.open()
    doc.new_page().insert_image(doc[0].rect, pixmap=pix)
    doc.save(path)
    return path


def test_scanned_pdf_is_read_with_ocr_and_confidence(tmp_path):
    import shutil

    pytest.importorskip("pytesseract")
    if not shutil.which("tesseract"):
        pytest.skip("Tesseract not installed")
    pages = parse(_scanned_pdf(tmp_path / "scan.pdf", "Glaciers retreat when summers warm."))
    assert "Glaciers" in pages[0].text and "warm" in pages[0].text
    assert 0 < pages[0].ocr_confidence <= 100
    chunk = chunk_pages(pages)[0]
    assert chunk.ocr_confidence == pages[0].ocr_confidence  # travels with the passage into the index


def test_scanned_pdf_without_tesseract_says_what_to_install(tmp_path, monkeypatch):
    pytesseract = pytest.importorskip("pytesseract")

    def missing(*a, **k):
        raise pytesseract.TesseractNotFoundError()

    monkeypatch.setattr(pytesseract, "image_to_data", missing)
    with pytest.raises(IngestError, match="Install Tesseract"):
        parse(_scanned_pdf(tmp_path / "scan.pdf", "Some scanned words here."))


def test_two_column_pdf_reads_left_column_first(tmp_path):
    import pymupdf as fitz

    doc = fitz.open()
    page = doc.new_page()  # 595 wide
    page.insert_textbox((50, 50, 545, 80), "A Title Across Both Columns")
    for i, y in enumerate((100, 200, 300)):
        page.insert_textbox((50, y, 280, y + 60), f"Left part {i} of the story.")
        page.insert_textbox((315, y, 545, y + 60), f"Right part {i} of the story.")
    doc.save(tmp_path / "cols.pdf")
    text = parse(tmp_path / "cols.pdf")[0].text
    order = [text.index(s) for s in ("A Title", "Left part 0", "Left part 1", "Left part 2", "Right part 0", "Right part 2")]
    assert order == sorted(order)


def test_pdf_table_becomes_markdown_rows(tmp_path):
    import pymupdf as fitz

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 60), "Results are shown below.")
    x, y, w, h = 72, 100, 120, 24
    for r, row in enumerate([["Model", "Recall"], ["BM25", "0.81"], ["Hybrid", "0.97"]]):
        for c, cell in enumerate(row):
            page.draw_rect((x + c * w, y + r * h, x + (c + 1) * w, y + (r + 1) * h), color=(0, 0, 0))
            page.insert_text((x + c * w + 5, y + r * h + 16), cell)
    doc.save(tmp_path / "table.pdf")
    text = parse(tmp_path / "table.pdf")[0].text
    assert "[Table 1]" in text and "Results are shown below." in text
    assert any("Hybrid" in line and "0.97" in line and "|" in line for line in text.splitlines())


def test_docx_page_breaks_give_page_numbers(tmp_path):
    import docx
    from docx.enum.text import WD_BREAK

    d = docx.Document()
    d.add_paragraph("First page text.")
    d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    d.add_paragraph("Second page text.")
    t = d.add_table(rows=1, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text = "cell a", "cell b"
    d.save(tmp_path / "p.docx")
    pages = parse(tmp_path / "p.docx")
    assert [p.number for p in pages] == [1, 2]
    assert "Second page" in pages[1].text and "cell a | cell b" in pages[1].text and "Second" not in pages[0].text


def test_pptx_gives_one_page_per_slide_with_tables_and_notes(tmp_path):
    from pptx import Presentation
    from pptx.util import Inches

    from ai_engine.ingestion import parse
    deck = Presentation()
    s1 = deck.slides.add_slide(deck.slide_layouts[1])
    s1.shapes.title.text = "Results"
    s1.placeholders[1].text = "Accuracy rose to 91%"
    s1.notes_slide.notes_text_frame.text = "Mention the sample size"
    s2 = deck.slides.add_slide(deck.slide_layouts[5])
    s2.shapes.title.text = "Table"
    t = s2.shapes.add_table(2, 2, Inches(1), Inches(2), Inches(4), Inches(1)).table
    for (r, c), v in {(0, 0): "model", (0, 1): "score", (1, 0): "A", (1, 1): "0.9"}.items():
        t.cell(r, c).text = v
    deck.slides.add_slide(deck.slide_layouts[6])  # blank slide: dropped
    path = tmp_path / "talk.pptx"
    deck.save(path)
    pages = parse(path)
    assert [p.number for p in pages] == [1, 2]
    assert pages[0].text == "Results\nAccuracy rose to 91%\n\nSpeaker notes: Mention the sample size"
    assert pages[1].text == "Table\nmodel | score\nA | 0.9"


def test_pdf_figures_tables_and_equations_become_regions_with_captions(tmp_path):
    import pymupdf as fitz

    doc = fitz.open()
    page = doc.new_page()
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 40), False)
    pix.clear_with(200)
    page.insert_image(fitz.Rect(72, 72, 372, 272), pixmap=pix)
    page.insert_text((72, 290), "Figure 2: Accuracy of each model.")
    page.insert_text((72, 340), "Table 1: Recall by method.")
    for r, row in enumerate([["Model", "Recall"], ["BM25", "0.81"]]):
        for c, cell in enumerate(row):
            page.draw_rect((72 + c * 120, 350 + r * 24, 72 + (c + 1) * 120, 350 + (r + 1) * 24), color=(0, 0, 0))
            page.insert_text((77 + c * 120, 366 + r * 24), cell)
    page.insert_text((72, 470), "score = softmax(QK^T / sqrt(d)) V      (3)")
    page.insert_text((72, 500), "The year (2020) is not an equation.")
    doc.save(tmp_path / "fig.pdf")
    regions = parse(tmp_path / "fig.pdf")[0].regions
    by = {r["kind"]: r for r in regions}
    assert set(by) == {"figure", "table", "equation"} and len(regions) == 3
    assert by["figure"]["label"] == "Figure 2" and "Accuracy" in by["figure"]["caption"]
    assert by["figure"]["bbox"] == [122.0, 72.0, 322.0, 272.0]  # the square image keeps its aspect ratio
    assert by["table"]["label"] == "Table 1"
    assert by["equation"]["label"] == "Equation (3)" and "softmax" in by["equation"]["caption"]


def test_two_column_paper_regions_start_from_captions(tmp_path):
    """LaTeX-style page: ruleless table with its caption above, a figure drawn as separate pieces, equation
    numbers on their own line, and body text that mentions "Table 1 shows" (not a caption)."""
    import pymupdf as fitz

    doc = fitz.open()
    page = doc.new_page()  # 612 x 792; columns 72-300 and 312-540
    prose = "Retrieval systems rank passages and then write grounded answers with citations for each claim."
    y = 80
    for _ in range(8):
        page.insert_text((72, y + 9), prose[:52], fontsize=9); y += 12
    page.insert_text((72, y + 9), "Table 1 shows the scores of every method we tried.", fontsize=9)
    for i, x in enumerate((90, 200)):  # a figure of two separate boxes, each with a label
        page.draw_rect((x, 200, x + 80, 260), color=(0, 0, 0))
        page.insert_text((x + 10, 235), ["Encoder", "Decoder"][i], fontsize=9)
    page.insert_text((72, 280), "Figure 1: The encoder and the decoder.", fontsize=9)
    y = 300
    for _ in range(4):
        page.insert_text((72, y + 9), prose[:52], fontsize=9); y += 12
    page.insert_text((140, 375), "h = tanh(W x + b)", fontsize=9)
    page.insert_text((285, 375), "(4)", fontsize=9)
    page.insert_text((72, 395), "(2020)", fontsize=9)
    y = 80
    for _ in range(10):
        page.insert_text((312, y + 9), prose[:52], fontsize=9); y += 12
    page.insert_text((360, 215), "Table 1: Recall at ten.", fontsize=9)
    for r, row in enumerate([["Method", "Recall"], ["BM25", "0.81"], ["Hybrid", "0.86"]]):
        for c, cell in enumerate(row):
            page.insert_text((360 + c * 90, 235 + r * 13), cell, fontsize=9)
    y = 290
    for _ in range(6):
        page.insert_text((312, y + 9), prose[:52], fontsize=9); y += 12
    doc.save(tmp_path / "paper.pdf")
    by = {r["label"]: r for r in parse(tmp_path / "paper.pdf")[0].regions}
    assert set(by) == {"Figure 1", "Table 1", "Equation (4)"}
    fig, tab, eq = by["Figure 1"]["bbox"], by["Table 1"]["bbox"], by["Equation (4)"]["bbox"]
    assert fig[0] <= 90 and fig[2] >= 280 and fig[1] <= 200 and fig[3] <= 262  # both boxes, not the caption
    assert tab[0] <= 360 and tab[1] > 215 and tab[3] < 270 and by["Table 1"]["kind"] == "table"
    assert "tanh" in by["Equation (4)"]["caption"] and eq[0] <= 140


def test_side_by_side_tables_get_one_box_each_and_mentions_are_not_captions(tmp_path):
    import pymupdf as fitz

    doc = fitz.open()
    page = doc.new_page()
    prose = "Retrieval systems rank passages and then write grounded answers with citations for each"
    page.insert_text((72, 90), "\n".join([prose] * 3 + ["Table 3. We find that larger models help with every dataset here", prose]),
                     fontsize=9)
    for x, label in ((100, "Table 1: Open-domain QA."), (340, "Table 2: Generation.")):
        page.insert_text((x, 200), label, fontsize=9)
        for r, row in enumerate([["Model", "Score"], ["RAG", "44.5"]]):
            for c, cell in enumerate(row):
                page.insert_text((x + c * 60, 220 + r * 13), cell, fontsize=9)
    page.insert_text((72, 300), "\n".join([prose] * 3), fontsize=9)
    doc.save(tmp_path / "side.pdf")
    by = {r["label"]: r["bbox"] for r in parse(tmp_path / "side.pdf")[0].regions}
    assert set(by) == {"Table 1", "Table 2"}
    assert by["Table 1"][2] < 300 and by["Table 2"][0] >= 340
