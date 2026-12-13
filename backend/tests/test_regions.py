"""Figures, tables and equations as page regions, with the original page image to check them against."""
from conftest import signup
from test_api import project, upload
from test_evidence_reports import ready


def figure_pdf() -> bytes:
    import pymupdf as fitz
    doc = fitz.open()
    page = doc.new_page()
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 40), False)
    pix.clear_with(120)
    page.insert_image(fitz.Rect(72, 72, 272, 272), pixmap=pix)
    page.insert_text((72, 290), "Figure 1: Attention weights across layers.")
    page.insert_text((72, 340), "Transformers rely on self attention to model tokens.")
    return doc.tobytes()


def test_regions_are_listed_and_rendered_from_the_original_pdf(client, fake):
    signup(client)
    pid = project(client)
    did = upload(client, pid, figure_pdf(), "fig.pdf").json()["id"]
    ready(client, pid, 1)
    page = client.get(f"/api/v1/documents/{did}/pages/1").json()
    [fig] = page["regions"]
    assert fig["kind"] == "figure" and fig["label"] == "Figure 1" and page["has_image"]
    assert client.get(f"/api/v1/documents/{did}/regions").json()["items"][0]["page"] == 1
    whole = client.get(f"/api/v1/documents/{did}/pages/1/image")
    crop = client.get(f"/api/v1/documents/{did}/pages/1/image", params={"region": 0})
    assert whole.headers["content-type"] == "image/png" and whole.content.startswith(b"\x89PNG")
    assert crop.status_code == 200 and len(crop.content) < len(whole.content)
    assert client.get(f"/api/v1/documents/{did}/pages/1/image", params={"region": 5}).status_code == 404
    assert client.get(f"/api/v1/documents/{did}/pages/9/image").status_code == 404
    signup(client, "other@x.com")  # another account can't see it
    assert client.get(f"/api/v1/documents/{did}/pages/1/image").status_code == 404
