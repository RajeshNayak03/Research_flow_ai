"""Report export from a saved research run (MS §5.15, API §11): Markdown, HTML, PDF, DOCX, PPTX, the claim and
reference tables as CSV or Excel, and references as BibTeX or RIS, with APA, IEEE, MLA, Harvard or Chicago
(author-date) reference lists. Deterministic: everything comes from the saved result and
document metadata, and a missing author, year or DOI stays missing (workflow §10: never invent one).

The report is built once as a list of blocks, then each format renders the same blocks."""
import html
import io
import re

PROVIDER = {"openalex": "OpenAlex", "crossref": "Crossref", "arxiv": "arXiv", "semantic_scholar": "Semantic Scholar",
            "pubmed": "PubMed", "url": "a link added by the user", "web": "web search"}


# ---------- references ----------
def _split(name: str) -> tuple[str, list[str]]:
    """'Ada M. Lovelace' or 'Lovelace, Ada M.' -> ('Lovelace', ['Ada', 'M.'])."""
    if "," in name:
        last, given = name.split(",", 1)
        return last.strip(), given.split()
    parts = name.split()
    return (parts[-1], parts[:-1]) if parts else ("", [])


def _initials(given: list[str]) -> str:
    return " ".join(g[0] + "." for g in given if g)


def _apa_authors(authors: list[str]) -> str:
    names = [f"{last}, {_initials(given)}".rstrip(", ") for last, given in map(_split, authors)]
    if len(names) > 20:  # APA 7: first 19, ellipsis, last
        return ", ".join(names[:19] + ["... " + names[-1]])
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + ", & " + names[-1]


def _ieee_authors(authors: list[str]) -> str:
    names = [f"{_initials(given)} {last}".strip() for last, given in map(_split, authors)]
    if len(names) > 6:
        return names[0] + " et al."
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + (", and " if len(names) > 2 else " and ") + names[-1]


def _full(last: str, given: list[str], inverted: bool) -> str:
    return f"{last}, {' '.join(given)}".rstrip(", ") if inverted else f"{' '.join(given)} {last}".strip()


def _mla_authors(authors: list[str]) -> str:
    """MLA 9: one author 'Last, First'; two 'Last, First, and First Last'; three or more 'Last, First, et al.'"""
    a = list(map(_split, authors))
    if len(a) >= 3:
        return _full(*a[0], True) + ", et al"
    return _full(*a[0], True) + (f", and {_full(*a[1], False)}" if len(a) == 2 else "")


def _harvard_authors(authors: list[str]) -> str:
    names = [f"{last}, {_initials(given)}".rstrip(", ") for last, given in map(_split, authors)]
    if len(names) > 3:
        return names[0] + " et al."
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _chicago_authors(authors: list[str]) -> str:
    """Chicago author-date: first author inverted, the rest 'First Last'; more than 10 -> first seven, et al."""
    a = list(map(_split, authors))
    if len(a) > 10:
        return ", ".join([_full(*a[0], True), *(_full(*x, False) for x in a[1:7])]) + ", et al"
    names = [_full(*a[0], True), *(_full(*x, False) for x in a[1:])]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + ", and " + names[-1]


STYLE_NAMES = {"apa": "APA", "ieee": "IEEE", "mla": "MLA", "harvard": "Harvard", "chicago": "Chicago"}


def _meta(c: dict, doc) -> dict:
    s = (doc.source if doc is not None else None) or {}
    return {"title": (doc.filename if doc is not None else c["filename"]), "authors": s.get("authors") or [],
            "year": s.get("year"), "venue": s.get("venue"), "doi": s.get("doi"), "url": s.get("url"),
            "kind": doc.kind if doc is not None else "upload", "preprint": s.get("is_preprint"),
            "uploaded": not s}


def _end(title: str) -> str:
    """Title followed by a period, without doubling end punctuation ("Large ...." or "Why?.")."""
    return title if title.rstrip().endswith((".", "?", "!")) else title + "."


def reference(c: dict, doc, style: str) -> str:
    """In a report: one numbered entry per cited passage (c has n and page), so [n] points at an exact page.
    In the reference library: c without n or page, one entry per document."""
    m = _meta(c, doc)
    page = f"p. {c['page']}" if c.get("page") else ""
    link = f"https://doi.org/{m['doi']}" if m["doi"] else m["url"]
    if style == "ieee":
        tail = ", ".join(str(x) for x in ["uploaded document" if m["uploaded"] else m["venue"], m["year"], page] if x)
        out = (_ieee_authors(m["authors"]) + ", " if m["authors"] else "") + \
            (f"\u201c{m['title']},\u201d {tail}." if tail else f"\u201c{m['title']}.\u201d")
        if m["doi"]:
            out += f" doi: {m['doi']}."
        elif m["url"]:
            out += f" [Online]. Available: {m['url']}"
        return (f"[{c['n']}] " if c.get("n") else "") + out
    num = f"{c['n']}. " if c.get("n") else ""
    at = f" ({page})" if page else ""
    where = "Uploaded document" if m["uploaded"] else m["venue"]
    if style == "mla":
        head = (_end(_mla_authors(m["authors"])) + " " if m["authors"] else "") + f"\u201c{_end(m['title'])}\u201d"
        tail = ", ".join(str(x) for x in [where, m["year"]] if x)
        return num + head + (f" {tail}." if tail else "") + (f" {link}." if link else "") + at
    if style == "harvard":
        year = f"({m['year']})" if m["year"] else "(no date)"
        head = f"{_harvard_authors(m['authors'])} {year}" if m["authors"] else f"{m['title']} {year}"
        title = f" \u2018{m['title']}\u2019," if m["authors"] else ","
        return num + head + title + (f" {where}." if where else "") + (f" Available at: {link}." if link else "") + at
    if style == "chicago":
        year = str(m["year"]) if m["year"] else "n.d."
        head = f"{_end(_chicago_authors(m['authors']))} {year}." if m["authors"] else f"{_end(m['title'])} {year}."
        title = f" \u201c{_end(m['title'])}\u201d" if m["authors"] else ""
        return num + head + title + (f" {_end(where)}" if where else "") + (f" {link}." if link else "") + at
    # APA 7
    year = f"({m['year']})" if m["year"] else "(n.d.)"
    head = f"{_apa_authors(m['authors'])} {year}. {_end(m['title'])}" if m["authors"] else f"{_end(m['title'])} {year}."
    tail = " [Uploaded document]." if m["uploaded"] else f" {m['venue']}." if m["venue"] else ""
    return (f"{c['n']}. " if c.get("n") else "") + f"{head}{tail}{' ' + link if link else ''}" + (f" ({page})" if page else "")


def missing(doc) -> list[str]:
    """Metadata a reference lacks, shown in the reference library (never filled in by guessing)."""
    s = doc.source or {}
    return [name for name, ok in [("authors", s.get("authors")), ("year", s.get("year")),
                                  ("DOI or link", s.get("doi") or s.get("url"))] if not ok]


def _sources(cites: list[dict], docs: dict) -> list[tuple[dict, object]]:
    """Unique cited documents in order of first citation."""
    seen, out = set(), []
    for c in cites:
        if c["document_id"] not in seen:
            seen.add(c["document_id"])
            out.append((c, docs.get(c["document_id"])))
    return out


def _bib_escape(s: str) -> str:
    return re.sub(r"([&%$#_])", r"\\\1", re.sub(r"[{}\\]", "", str(s)))


def bibtex(cites: list[dict], docs: dict) -> str:
    entries, keys = [], set()
    for c, doc in _sources(cites, docs):
        m = _meta(c, doc)
        last = re.sub(r"\W", "", _split(m["authors"][0])[0]).lower() if m["authors"] else "source"
        word = next((w for w in re.findall(r"[a-z]+", m["title"].lower()) if len(w) > 3), "doc")
        key = base = f"{last}{m['year'] or 'nd'}{word}"
        n = 0
        while key in keys:
            n += 1
            key = f"{base}{chr(96 + n)}"
        keys.add(key)
        article = m["kind"] == "paper" and m["venue"] and not m["preprint"]
        fields = [("title", m["title"]), ("author", " and ".join(m["authors"]) or None), ("year", m["year"]),
                  ("journal" if article else "howpublished", m["venue"]), ("doi", m["doi"]), ("url", m["url"]),
                  ("note", "Preprint" if m["preprint"] else "Uploaded document" if m["uploaded"] else None)]
        # doi and url are verbatim: escaping "_" would break the link
        body = ",\n".join(f"  {k} = {{{_bib_escape(v) if k not in ('doi', 'url') else re.sub(r'[{}]', '', str(v))}}}"
                           for k, v in fields if v)
        entries.append(f"@{'article' if article else 'misc'}{{{key},\n{body}\n}}")
    return "\n\n".join(entries) + "\n"


def ris(cites: list[dict], docs: dict) -> str:
    out = []
    for c, doc in _sources(cites, docs):
        m = _meta(c, doc)
        ty = "ELEC" if m["kind"] == "web" else "JOUR" if m["kind"] == "paper" and m["venue"] else "GEN"
        lines = [f"TY  - {ty}", *[f"AU  - {a}" for a in m["authors"]], f"TI  - {m['title']}"]
        lines += [f"PY  - {m['year']}"] * bool(m["year"]) + [f"JO  - {m['venue']}"] * bool(m["venue"])
        lines += [f"DO  - {m['doi']}"] * bool(m["doi"]) + [f"UR  - {m['url']}"] * bool(m["url"])
        out.append("\n".join([*lines, "ER  - "]))
    return "\n\n".join(out) + "\n"


# ---------- report blocks ----------
def blocks(run, docs: dict, style: str) -> list[tuple[str, str]]:
    """[(kind, text)] with kind h1 | h2 | p | li | small. Text is plain; renderers escape it."""
    res, opts = run.result, run.options or {}
    fact = opts.get("mode") == "fact_check"
    model = res.get("model") or "unknown model"
    b = [("h1", run.question), ("small", f"ResearchFlow AI {'fact check' if fact else 'research report'} · "
                                         f"{run.created_at:%Y-%m-%d} · answered by {model}")]
    b += [("h2", "Claim checked" if fact else "Objective"), ("p", run.question)]

    b.append(("h2", "Methodology"))
    providers = [PROVIDER.get(p, p) for p in opts.get("providers") or []]
    b.append(("p", "Sources searched: " + ", ".join(["sources already in this project", *providers]) + "."))
    f = opts.get("filters") or {}
    limits = [x for x in [
        f.get("year_from") and f"published from {f['year_from']}", f.get("year_to") and f"up to {f['year_to']}",
        f.get("peer_reviewed_only") and "peer-reviewed only", f.get("include_preprints") is False and "no preprints",
        f.get("domains") and "only " + ", ".join(f["domains"]), f.get("exclude_domains") and "excluding " + ", ".join(f["exclude_domains"])] if x]
    if limits:
        b.append(("p", "Source filters: " + "; ".join(limits) + "."))
    if run.plan:
        b.append(("p", "Sub-questions searched besides the main question:"))
        b += [("li", q) for q in run.plan]
    b.append(("p", "Each passage was judged against the claim by a language model, and the label was then computed by fixed rules."
               if fact else "Each claim in the answer was checked against the passage it cites, and sources that disagree were looked for."))
    b.append(("p", "Automated checks are fallible signals, not proof. Review the cited passages before relying on a conclusion."))

    if fact:
        b += [("h2", "Verdict"), ("p", f"{res.get('verdict', 'insufficient').capitalize()}. {res['answer']}")]
        if res.get("evidence"):
            b.append(("h2", "Evidence"))
            b += [("li", f"[{e['citation']}] {e['relation']}: {e['rationale']}") for e in res["evidence"]]
    else:
        b.append(("h2", "Findings"))
        b += [("p", para) for para in (res.get("answer") or "").split("\n") if para.strip()]
        if res.get("claims"):
            b.append(("h2", "Claim checks"))
            b += [("li", f"{c['text']} ({c['verdict']}{': ' + c['reason'] if c.get('reason') else ''})"
                   + (" Sources: " + ", ".join(f"[{s['citation']}] {s['stance']}" for s in c["stances"]) + "." if c.get("stances") else ""))
                  for c in res["claims"]]
        if res.get("contradictions"):
            b.append(("h2", "Where sources disagree"))
            for c in res["contradictions"]:
                b.append(("p", c["topic"]))
                b += [("li", f"[{s['citation']}] {s['position']}") for s in c["sides"]]
        if res.get("comparison"):
            t = res["comparison"]
            b += [("h2", "Comparison"), ("p", f"{', '.join(t['items'])} compared on {', '.join(t['dimensions'])}. "
                                              "Each cell was checked against the passage it cites.")]
            b += [("li", f"{c['item']}, {c['dimension']}: {c['text']}") for c in t["cells"]]

    if res.get("limitations"):
        b.append(("h2", "Limitations"))
        b += [("li", x) for x in res["limitations"]]
    if res.get("citations"):
        b.append(("h2", f"References ({STYLE_NAMES[style]})"))
        first: dict[str, int] = {}  # one full reference per source; later passages of it point back
        for c in res["citations"]:
            if c["document_id"] in first:
                b.append(("p", f"{'[%d]' % c['n'] if style == 'ieee' else '%d.' % c['n']} See [{first[c['document_id']]}], p. {c['page']}."))
            else:
                first[c["document_id"]] = c["n"]
                b.append(("p", reference(c, docs.get(c["document_id"]), style)))
    return b


def markdown(b: list[tuple[str, str]]) -> str:
    fmt = {"h1": "# {}", "h2": "## {}", "li": "- {}", "p": "{}", "small": "_{}_"}
    out, prev = "", None
    for kind, text in b:
        text = re.sub(r"([\\`*_#<>])", r"\\\1", text)  # keep source text from turning into markup
        out += ("\n" if kind == prev == "li" else "\n\n" if out else "") + fmt[kind].format(text)
        prev = kind
    return out + "\n"


def to_html(b: list[tuple[str, str]], title: str) -> str:
    body, in_list = [], False
    for kind, text in b:
        if kind == "li" and not in_list:
            body.append("<ul>"); in_list = True
        if kind != "li" and in_list:
            body.append("</ul>"); in_list = False
        tag = {"small": "p class=meta"}.get(kind, kind)
        body.append(f"<{tag}>{html.escape(text)}</{kind if kind != 'small' else 'p'}>")
    if in_list:
        body.append("</ul>")
    css = ("body{font-family:Georgia,serif;max-width:46em;margin:2em auto;padding:0 1em;line-height:1.55;color:#1d232b}"
           "h1{font-size:1.6em}h2{font-size:1.2em;margin-top:1.4em}.meta{color:#5b6573;font-size:.9em}li{margin:.2em 0}")
    return (f"<!doctype html><html lang=en><head><meta charset=utf-8><title>{html.escape(title)}</title>"
            f"<style>{css}</style></head><body>{''.join(body)}</body></html>")


def pdf(b: list[tuple[str, str]], title: str) -> bytes:
    import pymupdf

    story = pymupdf.Story(html=to_html(b, title), user_css="body{font-family:serif;font-size:11pt}h1{font-size:18pt}h2{font-size:13pt}")
    buf = io.BytesIO()
    writer = pymupdf.DocumentWriter(buf)
    page, where, more = pymupdf.paper_rect("a4"), pymupdf.paper_rect("a4") + (54, 54, -54, -54), True
    while more:
        device = writer.begin_page(page)
        more, _ = story.place(where)
        story.draw(device)
        writer.end_page()
    writer.close()
    return buf.getvalue()


def docx(b: list[tuple[str, str]]) -> bytes:
    from docx import Document as Docx

    d = Docx()
    for kind, text in b:
        if kind in ("h1", "h2"):
            d.add_heading(text, level=1 if kind == "h1" else 2)
        elif kind == "li":
            d.add_paragraph(text, style="List Bullet")
        else:
            d.add_paragraph().add_run(text).italic = kind == "small"
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def tables(run, docs: dict, style: str) -> dict[str, list[list]]:
    """The report's structured parts as sheets: claims with verdicts and stances, the comparison, and references."""
    res = run.result
    out = {"Claims": [["Claim", "Verdict", "Reason", "Citations", "Stances"]] + [
        [c["text"], c["verdict"], c.get("reason", ""), ", ".join(f"[{n}]" for n in c.get("citations", [])),
         "; ".join(f"[{s['citation']}] {s['stance']}" for s in c.get("stances") or [])] for c in res.get("claims") or []]}
    if res.get("evidence"):  # fact check
        out["Evidence"] = [["Citation", "Relation", "Rationale"]] + [[f"[{e['citation']}]", e["relation"], e["rationale"]]
                                                                    for e in res["evidence"]]
    if res.get("comparison"):
        out["Comparison"] = [["Item", "Dimension", "Verdict", "Statement", "Citations"]] + [
            [c["item"], c["dimension"], c["verdict"], c["text"], ", ".join(f"[{n}]" for n in c["citations"])]
            for c in res["comparison"]["cells"]]
    out["References"] = [["N", "Document", "Page", "Passage", "Reference"]] + [
        [c["n"], c.get("filename", ""), c.get("page"), (c.get("text") or "")[:500], reference({**c, "n": None}, docs.get(c["document_id"]), style)]
        for c in res.get("citations") or []]
    return out


def csv_(t: dict[str, list[list]]) -> bytes:
    """One CSV of claims (or fact-check evidence) followed, after a blank row, by the references."""
    import csv

    buf = io.StringIO()
    w = csv.writer(buf)
    main = "Evidence" if "Evidence" in t else "Claims"
    w.writerows(t[main]); w.writerow([]); w.writerows(t["References"])
    return ("\ufeff" + buf.getvalue()).encode()  # BOM so Excel opens UTF-8 correctly


def xlsx(t: dict[str, list[list]]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in t.items():
        ws = wb.create_sheet(name)
        for r in rows:
            ws.append(r)
        for cell in ws[1]:
            cell.font = Font(bold=True)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def pptx(b: list[tuple[str, str]]) -> bytes:
    """Title slide, then one slide per report section; long sections continue on more slides."""
    from pptx import Presentation
    from pptx.util import Pt

    deck = Presentation()
    first = deck.slides.add_slide(deck.slide_layouts[0])
    first.shapes.title.text = b[0][1]
    first.placeholders[1].text = next((t for k, t in b if k == "small"), "")
    sections, cur = [], None
    for kind, text in b[2:]:
        if kind == "h2":
            cur = [text, []]
            sections.append(cur)
        elif cur is not None:
            cur[1].append((kind, text))
    for title, items in sections:
        for i in range(0, max(len(items), 1), 6):  # shortcut: 6 items per slide, no measuring of text height
            slide = deck.slides.add_slide(deck.slide_layouts[1])
            slide.shapes.title.text = title + (" (continued)" if i else "")
            tf = slide.placeholders[1].text_frame
            for j, (kind, text) in enumerate(items[i:i + 6]):
                p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
                p.text, p.level = text[:600], 1 if kind == "li" else 0
                p.font.size = Pt(14)
    buf = io.BytesIO()
    deck.save(buf)
    return buf.getvalue()


MEDIA = {"md": "text/markdown; charset=utf-8", "html": "text/html; charset=utf-8", "pdf": "application/pdf",
         "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
         "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
         "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "csv": "text/csv; charset=utf-8",
         "bib": "application/x-bibtex; charset=utf-8", "ris": "application/x-research-info-systems; charset=utf-8"}


def render(run, docs: dict, fmt: str, style: str) -> tuple[bytes, str, str]:
    cites = run.result.get("citations", [])
    if fmt == "bib":
        return bibtex(cites, docs).encode(), MEDIA[fmt], "bib"
    if fmt == "ris":
        return ris(cites, docs).encode(), MEDIA[fmt], "ris"
    if fmt in ("csv", "xlsx"):
        t = tables(run, docs, style)
        return (csv_(t) if fmt == "csv" else xlsx(t)), MEDIA[fmt], fmt
    b = blocks(run, docs, style)
    data = {"md": lambda: markdown(b).encode(), "html": lambda: to_html(b, run.question).encode(),
            "pdf": lambda: pdf(b, run.question), "docx": lambda: docx(b), "pptx": lambda: pptx(b)}[fmt]()
    return data, MEDIA[fmt], fmt


def filename(question: str, ext: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", question.lower()).strip("-")[:60] or "report"
    return f"{slug}.{ext}"
