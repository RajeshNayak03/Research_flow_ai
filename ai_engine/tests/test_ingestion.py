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
