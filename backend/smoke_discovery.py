"""Live check of source discovery with the real APIs, models and LLM gateway (needs network).

    python backend/smoke_discovery.py            # providers, OA PDF download, then a full Academic run
    python backend/smoke_discovery.py --apis     # providers and PDF download only (no models)

The full run uses a throwaway data folder, so it never touches the app's real database or index.
"""
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "ai_engine"), str(ROOT)]
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="rf-smoke-")
os.environ["RF_DATA_DIR"] = os.environ["DATA_DIR"]

Q = "How does retrieval-augmented generation reduce hallucination in large language models?"


def apis():
    from ai_engine import discovery
    from external_apis import search

    t = time.time()
    out = search(Q, providers=["openalex", "crossref", "arxiv", "semantic_scholar", "web"], limit=5)
    print(f"search: {time.time() - t:.1f}s counts={out['counts']} errors={out['errors']}")
    for r in out["results"][:8]:
        print(f"  [{r['source']}] {r['year']} {r['title'][:70]!r} doi={r['doi']} pdf={bool(r['pdf_url'])} "
              f"peer_reviewed={r['peer_reviewed']} abstract={bool(r['abstract'])}")
    recs, rep = discovery.find(Q, ["openalex", "arxiv"], {"year_from": 2020, "peer_reviewed_only": False})
    print(f"find (2020+): {len(recs)} usable")
    pdf = next((r for r in recs if r.get("pdf_url")), None)
    if pdf:
        t = time.time()
        pages, full = discovery.pages(pdf, full_text=True)
        print(f"pdf: full_text={full} pages={len(pages)} {time.time() - t:.1f}s from {pdf['pdf_url']}")


def full_run():
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as c:
        c.post("/api/v1/auth/register", json={"email": "smoke@example.com", "password": "password1234", "name": "S"})
        pid = c.post("/api/v1/projects", json={"name": "Smoke"}).json()["id"]
        rid = c.post("/api/v1/research", json={"project_id": pid, "question": Q, "mode": "academic",
                                               "filters": {"year_from": 2020}}).json()["id"]
        t = time.time()
        while (r := c.get(f"/api/v1/research/{rid}").json())["status"] == "planning":
            time.sleep(1)
        print(f"plan ({time.time() - t:.0f}s): {r['plan']}")
        c.post(f"/api/v1/research/{rid}/approve", json={"subquestions": r["plan"] or []})
        seen = 0
        while True:
            r = c.get(f"/api/v1/research/{rid}").json()
            evs = c.get(f"/api/v1/research/{rid}/events").text  # replay; print only status lines we haven't shown
            lines = [l for l in evs.splitlines() if l.startswith("data: ") and ('"type": "status"' in l or '"type": "evidence"' in l)]
            for l in lines[seen:]:
                print("  ", l[6:200])
            seen = len(lines)
            if r["status"] not in ("running",):
                break
            time.sleep(2)
        print(f"status={r['status']} after {time.time() - t:.0f}s error={r['error']!r}")
        res = r["result"] or {}
        print("report status:", res.get("status"), "model:", res.get("model"), res.get("provider"))
        print("answer:", (res.get("answer") or "")[:800])
        for cl in res.get("claims", []):
            print(f"  claim [{cl['verdict']}] {cl['text'][:120]}")
        import ai_engine
        print("top passages for the question (reranker score):")
        for p in ai_engine.search(pid, Q, k=5):
            print(f"  {p['score']:.2f} {p['title'][:60]!r} p.{p['page']}")
        for cte in res.get("citations", []):
            print(f"  [{cte['n']}] {cte['filename'][:80]} p.{cte['page']}")
        docs = c.get(f"/api/v1/projects/{pid}/documents").json()["items"]
        print(f"{len(docs)} sources saved:")
        for d in docs:
            s = d["source"]
            print(f"  {d['kind']} {d['status']} {d['filename'][:60]!r} via {s['provider']} doi={s['doi']} "
                  f"full_text={s['full_text']} pages={d['pages']}")


if __name__ == "__main__":
    apis()
    if "--apis" not in sys.argv:
        full_run()
