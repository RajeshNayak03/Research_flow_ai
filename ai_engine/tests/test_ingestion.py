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
