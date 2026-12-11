import asyncio
import hashlib
import json
from contextlib import asynccontextmanager
from datetime import datetime, time, timezone
import threading
import time as clock
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.concurrency import iterate_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr, Field, StringConstraints
from sqlalchemy import func, or_
from sqlalchemy.orm import Session as DB

from . import config  # first: puts ai_engine and the repo root on sys.path
import ai_engine
from ai_engine import discovery
from ai_engine.discovery import ACADEMIC
import llm_gateway.config as gw

from . import db as dbm, discover, export, ingest, llm, rag
from .auth import check_password, current_user, end_session, hash_password, start_session
from .db import Chunk, Document, Message, Project, ResearchRun, Usage, User, get_db

TERMINAL = {"ready", "failed"}


@asynccontextmanager
async def lifespan(_: FastAPI):
    if dbm.engine is None:
        dbm.init()
    llm.install_usage_sink()
    with dbm.SessionLocal() as db:  # uploads interrupted by a restart can't resume; say so instead of hanging
        db.query(Document).filter(Document.status.notin_(TERMINAL)).update(
            {"status": "failed", "error": "Interrupted by a server restart. Upload again."})
        # A run's plan is saved, so a run cut off mid-way goes back to plan review and can be run again.
        db.query(ResearchRun).filter_by(status="running").update(
            {"status": "awaiting_approval", "error": "Interrupted by a server restart. Review the plan and run it again."})
        db.query(ResearchRun).filter_by(status="planning").update(
            {"status": "failed", "error": "Interrupted by a server restart while planning. Start again."})
        for d in db.query(Document).filter(Document.extraction.isnot(None)):
            if d.extraction.get("status") == "running":
                d.extraction = {"status": "failed", "error": "Interrupted by a server restart. Extract again."}
        for d in db.query(Document).filter(Document.screening.isnot(None)):
            if d.screening.get("status") == "running":
                d.screening = None  # back to "not screened"
        for d in db.query(Document).filter(Document.integrity.isnot(None)):
            if d.integrity.get("status") == "running":
                d.integrity = None
        for p in db.query(Project).filter(Project.review.isnot(None)):
            if p.review.get("status") == "running":
                p.review = {"status": "failed", "error": "Interrupted by a server restart. Run it again."}
        db.commit()
    yield


app = FastAPI(title="ResearchFlow AI API", version="0.2.0", lifespan=lifespan)
api = APIRouter(prefix="/api/v1")


# ---------- schemas ----------
class Register(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    name: str = Field(default="", max_length=100)


class Login(BaseModel):
    email: EmailStr
    password: str


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)


class ProjectPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    allow_cloud_for_documents: bool | None = None


class ChatIn(BaseModel):
    project_id: str
    message: str = Field(min_length=1, max_length=4000)
    mode: Literal["quick", "document"] = "quick"  # deep research runs through /research (plan approval)
    document_ids: list[str] | None = None


def user_out(u: User):
    return {"id": u.id, "email": u.email, "name": u.name, "created_at": u.created_at}


def project_out(p: Project, db: DB):
    n = db.query(func.count(Document.id)).filter_by(project_id=p.id).scalar()
    return {"id": p.id, "name": p.name, "description": p.description, "created_at": p.created_at,
            "allow_cloud_for_documents": p.allow_cloud_for_documents, "document_count": n}


def doc_out(d: Document):
    return {k: getattr(d, k) for k in ("id", "project_id", "filename", "kind", "size", "status", "error", "pages",
                                       "chunks", "source", "created_at")}


def own_project(db: DB, user: User, pid: str) -> Project:
    p = db.get(Project, pid)
    if not p or p.user_id != user.id:
        raise HTTPException(404, "Project not found")  # 404, not 403, so ids of other users stay hidden
    return p


def own_doc(db: DB, user: User, did: str) -> Document:
    d = db.get(Document, did)
    if not d or d.user_id != user.id:
        raise HTTPException(404, "Document not found")
    return d


# ---------- auth ----------
@api.post("/auth/register", status_code=201)
def register(body: Register, resp: Response, db: DB = Depends(get_db)):
    email = body.email.lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(409, "An account with this email already exists. Log in instead.")
    u = User(email=email, name=body.name, password_hash=hash_password(body.password))
    db.add(u); db.commit()
    start_session(db, u, resp)
    return user_out(u)


@api.post("/auth/login")
def login(body: Login, resp: Response, db: DB = Depends(get_db)):
    u = db.query(User).filter_by(email=body.email.lower()).first()
    if not u or not check_password(u, body.password):
        raise HTTPException(401, "Wrong email or password")
    start_session(db, u, resp)
    return user_out(u)


@api.post("/auth/logout", status_code=204)
def logout(req: Request, resp: Response, db: DB = Depends(get_db)):
    end_session(db, req, resp)


@api.get("/me")
def me(user: User = Depends(current_user)):
    return user_out(user)


# ---------- projects ----------
@api.get("/projects")
def list_projects(user: User = Depends(current_user), db: DB = Depends(get_db)):
    ps = db.query(Project).filter_by(user_id=user.id).order_by(Project.created_at.desc()).all()
    return {"items": [project_out(p, db) for p in ps]}


@api.post("/projects", status_code=201)
def create_project(body: ProjectIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    p = Project(user_id=user.id, name=body.name, description=body.description)
    db.add(p); db.commit()
    return project_out(p, db)


@api.get("/projects/{pid}")
def get_project(pid: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    return project_out(own_project(db, user, pid), db)


@api.patch("/projects/{pid}")
def patch_project(pid: str, body: ProjectPatch, user: User = Depends(current_user), db: DB = Depends(get_db)):
    p = own_project(db, user, pid)
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(p, k, v)
    db.commit()
    return project_out(p, db)


@api.delete("/projects/{pid}", status_code=204)
def delete_project(pid: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    p = own_project(db, user, pid)
    for d in db.query(Document).filter_by(project_id=p.id):
        _remove_doc_files(d)
    db.delete(p); db.commit()


# ---------- documents ----------
def _upload_path(d: Document):
    ext = {"pdf": ".pdf", "docx": ".docx", "txt": ".txt"}[d.kind]  # ai_engine picks the parser by extension
    return config.DATA_DIR / "uploads" / (d.id + ext)


def _remove_doc_files(d: Document):
    ingest.delete_index(d.project_id, d.id)
    if d.source is None:  # fetched papers and web results keep only their indexed text, no file
        _upload_path(d).unlink(missing_ok=True)


@api.post("/projects/{pid}/documents/upload", status_code=202)
async def upload(pid: str, file: UploadFile, tasks: BackgroundTasks, user: User = Depends(current_user),
                 db: DB = Depends(get_db)):
    p = own_project(db, user, pid)
    data = await file.read(config.MAX_UPLOAD_BYTES + 1)
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File is larger than 25 MB")
    kind = ingest.detect_kind(file.filename or "", data[:8])
    if not kind:
        raise HTTPException(415, "Only PDF, DOCX and TXT files are supported")
    sha = hashlib.sha256(data).hexdigest()
    if dup := db.query(Document).filter_by(project_id=p.id, sha256=sha).filter(Document.status != "failed").first():
        return {**doc_out(dup), "duplicate": True}
    d = Document(project_id=p.id, user_id=user.id, filename=(file.filename or "upload")[:255], kind=kind,
                 size=len(data), sha256=sha)
    db.add(d); db.commit()
    _upload_path(d).parent.mkdir(parents=True, exist_ok=True)
    _upload_path(d).write_bytes(data)
    tasks.add_task(ingest.process, d.id, str(_upload_path(d)))
    return {**doc_out(d), "duplicate": False}


@api.get("/projects/{pid}/documents")
def list_documents(pid: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    own_project(db, user, pid)
    ds = db.query(Document).filter_by(project_id=pid).order_by(Document.created_at.desc()).all()
    return {"items": [doc_out(d) for d in ds]}


@api.get("/documents/{did}")
def get_document(did: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    return doc_out(own_doc(db, user, did))


@api.delete("/documents/{did}", status_code=204)
def delete_document(did: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    d = own_doc(db, user, did)
    _remove_doc_files(d)
    db.delete(d); db.commit()


@api.get("/documents/{did}/pages/{page}")
def get_page(did: str, page: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    d = own_doc(db, user, did)
    cs = db.query(Chunk).filter_by(document_id=d.id, page=page).order_by(Chunk.idx).all()
    if not cs:
        raise HTTPException(404, "Page not found")
    return {"document_id": d.id, "page": page, "pages": d.pages,
            "chunks": [{"chunk_id": c.id, "text": c.text} for c in cs]}


def sse(event_id: int, event: str, data: dict) -> str:
    return f"id: {event_id}\nevent: {event}\ndata: {json.dumps(data, default=str)}\n\n"


@api.get("/documents/{did}/events")
async def document_events(did: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    own_doc(db, user, did)

    async def gen():
        last, n = None, 0
        for _ in range(1200):  # ~10 minutes, then the client falls back to GET /documents/{id}
            with dbm.SessionLocal() as s:
                d = s.get(Document, did)
            if d is None:
                return
            if d.status != last:
                n, last = n + 1, d.status
                yield sse(n, "document.status", doc_out(d))
                if d.status in TERMINAL:
                    return
            else:
                yield ": heartbeat\n\n"
            await asyncio.sleep(0.5)

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache, no-transform"})


# ---------- chat ----------
@api.get("/projects/{pid}/messages")
def list_messages(pid: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    own_project(db, user, pid)
    ms = db.query(Message).filter_by(project_id=pid).order_by(Message.created_at).all()
    return {"items": [{k: getattr(m, k) for k in ("id", "role", "mode", "content", "citations", "model", "provider",
                                                  "fallback", "created_at")} for m in ms]}


@api.post("/chat")
async def chat(body: ChatIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    p = own_project(db, user, body.project_id)
    if body.document_ids:
        for did in body.document_ids:
            own_doc(db, user, did)
    has_docs = db.query(Document).filter_by(project_id=p.id, status="ready").first() is not None
    if body.mode == "document" and not has_docs:
        raise HTTPException(409, "This project has no processed documents yet. Upload a file first.")
    db.add(Message(project_id=p.id, role="user", mode=body.mode, content=body.message)); db.commit()
    allow_cloud = p.allow_cloud_for_documents

    async def gen():
        n = 0

        def ev(event, data):
            nonlocal n
            n += 1
            return sse(n, event, data)

        try:
            if has_docs:
                async for chunk in _grounded(p.id, body, allow_cloud, ev):
                    yield chunk
            else:
                async for chunk in _general(user.id, p.id, body, ev):
                    yield chunk
        except llm.ModelUnavailable as e:
            yield ev("job.failed", {"error": f"No model available: {e}"})
        except Exception:
            yield ev("job.failed", {"error": "Something went wrong while answering. Check that Ollama is running, then try again."})

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache, no-transform"})


async def _grounded(pid, body, allow_cloud, ev):
    """Quick/document mode over the project's documents: ai_engine retrieves, answers and checks citations."""
    stream = ai_engine.answer_stream(pid, body.message, allow_cloud=allow_cloud, doc_ids=body.document_ids)
    async for e in iterate_in_threadpool(stream):
        if e["type"] == "evidence":
            yield ev("retrieval.completed", {"passages": [rag.passage(x) for x in e["items"]]})
        elif e["type"] == "model" and e.get("provider"):
            yield ev("model.selected", {k: e.get(k) or "" for k in ("provider", "model", "fallback_reason")} | {"fallback": bool(e.get("fallback"))})
        elif e["type"] == "done":
            text, cites = rag.renumber(e["answer"], e["citations"])
            if e["status"] == "insufficient_evidence":
                text = "I couldn't find passages in your documents that answer this question."
            yield ev("report.delta", {"text": text})
            yield ev("job.completed", _save(pid, body.mode, text, cites, e.get("model"), e["status"]))


async def _general(user_id, pid, body, ev):
    """Quick mode with no documents: general knowledge, clearly labelled as unsourced."""
    yield ev("retrieval.completed", {"passages": []})
    meta, parts = None, []
    messages = [{"role": "system", "content": rag.SYSTEM_NO_SOURCES}, {"role": "user", "content": body.message}]
    async for item in llm.stream_chat(user_id, messages, private=False, allow_cloud=False):
        if item["type"] == "model":
            meta = item
            yield ev("model.selected", item)
        else:
            parts.append(item["text"])
            yield ev("report.delta", {"text": item["text"]})
    yield ev("job.completed", _save(pid, body.mode, "".join(parts), [], meta, "general"))


def _save(pid, mode, answer, cites, meta, status, claims=None, limitations=None, **extra) -> dict:
    meta = meta or {}
    with dbm.SessionLocal() as s:
        m = Message(project_id=pid, role="assistant", mode=mode, content=answer, citations=cites,
                    model=meta.get("model") or "", provider=meta.get("provider") or "", fallback=bool(meta.get("fallback")))
        s.add(m); s.commit()
        # status: answered | uncited (no valid citation: not grounded) | insufficient_evidence | general | completed | partial
        return {"message_id": m.id, "answer": answer, "citations": cites, "model": m.model, "provider": m.provider,
                "fallback": m.fallback, "fallback_reason": meta.get("fallback_reason") or "", "status": status,
                "claims": claims or [], "limitations": limitations or [], **extra}


# ---------- deep research runs: plan approval, cancel, resume ----------
ACTIVE_RUN = {"planning", "running"}  # a worker thread owns the run in these states
_cancels: dict[str, threading.Event] = {}


Provider = Literal["openalex", "crossref", "arxiv", "semantic_scholar", "web"]
Domain = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")]


class SourceFilters(BaseModel):
    year_from: int | None = Field(default=None, ge=1500, le=2100)
    year_to: int | None = Field(default=None, ge=1500, le=2100)
    include_preprints: bool = True
    peer_reviewed_only: bool = False
    domains: list[Domain] = Field(default=[], max_length=20)
    exclude_domains: list[Domain] = Field(default=[], max_length=20)


class ResearchIn(BaseModel):
    project_id: str
    question: str = Field(min_length=8, max_length=4000)
    document_ids: list[str] | None = None
    # academic: papers only, by default from all four academic APIs. deep: uploads plus any providers chosen.
    # fact_check: `question` is the claim; no plan step, it runs at once (MS §5.10).
    mode: Literal["deep", "academic", "fact_check"] = "deep"
    providers: list[Provider] | None = None
    filters: SourceFilters = SourceFilters()


class PlanIn(BaseModel):
    # The main question is always searched too, so an empty list is a valid plan.
    subquestions: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]] = Field(max_length=8)


def run_out(r: ResearchRun):
    return {k: getattr(r, k) for k in ("id", "project_id", "question", "document_ids", "options", "status", "plan",
                                       "result", "error", "created_at")} | {"event_count": len(r.events or [])}


def own_run(db: DB, user: User, rid: str) -> ResearchRun:
    r = db.get(ResearchRun, rid)
    if not r or r.user_id != user.id:
        raise HTTPException(404, "Research run not found")
    return r


def _update_run(rid: str, only_if: set[str] | None = None, **fields) -> bool:
    """Write fields unless the run has left only_if meanwhile (a Cancel always wins over a finishing worker)."""
    with dbm.SessionLocal() as s:
        r = s.get(ResearchRun, rid)
        if r is None or (only_if and r.status not in only_if):
            return False
        for k, v in fields.items():
            setattr(r, k, v)
        s.commit()
        return True


def _emit(rid: str, event: dict) -> None:
    with dbm.SessionLocal() as s:
        r = s.get(ResearchRun, rid)
        if r is not None and r.status in ACTIVE_RUN:
            r.events = [*(r.events or []), event]
            s.commit()


def _plan_job(rid: str, question: str) -> None:
    plan = ai_engine.plan_research(question)  # [] when no model answered; the user can still write their own
    _update_run(rid, {"planning"}, status="awaiting_approval", plan=plan,
                error="" if plan else "The model could not suggest sub-questions. Add your own, or run with the main question only.")


def _wait_for_documents(rid: str, pid: str, doc_ids: list[str] | None, cancel: threading.Event,
                        need_docs: bool = True) -> None:
    """Files uploaded with the question may still be processing when the plan is approved."""
    told = False
    for _ in range(600):
        with dbm.SessionLocal() as s:
            q = s.query(Document).filter_by(project_id=pid)
            if doc_ids:
                q = q.filter(Document.id.in_(doc_ids))
            busy = q.filter(Document.status.notin_(TERMINAL)).count()
            ready = q.filter_by(status="ready").count()
        if not busy:
            if not ready and (need_docs or doc_ids):
                raise ValueError("None of the selected documents could be processed. Upload them again.")
            return
        if cancel.is_set():
            raise ai_engine.Cancelled()
        if not told:
            _emit(rid, {"type": "status", "step": "wait", "message": f"Waiting for {busy} document(s) to finish processing"})
            told = True
        clock.sleep(1)
    raise ValueError("Documents took longer than 10 minutes to process.")


def _research_job(rid: str, cancel: threading.Event) -> None:
    try:
        with dbm.SessionLocal() as s:
            r = s.get(ResearchRun, rid)
            pid, question, doc_ids, plan = r.project_id, r.question, r.document_ids, r.plan or []
            uid, opts = r.user_id, r.options or {}
            allow_cloud = s.get(Project, pid).allow_cloud_for_documents
        providers = opts.get("providers") or []
        _wait_for_documents(rid, pid, doc_ids, cancel, need_docs=not providers)
        find = discover.make(pid, uid, providers, opts.get("filters")) if providers else None
        emit = lambda e: e["type"] != "done" and _emit(rid, e)
        if opts.get("mode") == "fact_check":
            result = _fact_result(pid, ai_engine.check_fact(pid, question, on_event=emit, allow_cloud=allow_cloud,
                                                            doc_ids=doc_ids, cancel=cancel, discover=find))
        else:
            result = _research_result(pid, ai_engine.run_research(pid, question, on_event=emit, allow_cloud=allow_cloud,
                                                                  doc_ids=doc_ids, subquestions=plan, cancel=cancel,
                                                                  discover=find))
        _update_run(rid, {"running"}, status="completed", result=result)
    except ai_engine.Cancelled:
        pass  # the cancel endpoint already set the status
    except llm.ModelUnavailable as e:
        _update_run(rid, {"running"}, status="failed", error=f"No model available: {e}")
    except ValueError as e:
        _update_run(rid, {"running"}, status="failed", error=str(e))
    except Exception:
        _update_run(rid, {"running"}, status="failed",
                    error="Something went wrong during research. Check that Ollama is running, then try again.")
    finally:
        _cancels.pop(rid, None)


def _research_result(pid: str, item: dict) -> dict:
    contra = item.get("contradictions", [])
    text, cites = rag.renumber(item["answer"] or "", item["citations"],
                               also=[s["evidence_id"] for c in contra for s in c["sides"]])
    if item["status"] == "insufficient_evidence" and not text:
        text = "I couldn't find enough evidence in the searched sources to answer this."
    ids = {c["evidence_id"]: c["n"] for c in cites}
    claims = [{"text": rag.number_claim(c["text"], ids), "verdict": c["verdict"], "reason": c.get("reason", ""),
               "citations": [ids[i] for i in c.get("evidence_ids", []) if i in ids],
               "stances": [{"citation": ids[i], "stance": st} for i, st in (c.get("stances") or {}).items() if i in ids]}
              for c in item.get("claims", [])]
    contradictions = [{"topic": c["topic"], "sides": [{"citation": ids[s["evidence_id"]], "position": s["position"]}
                                                      for s in c["sides"] if s["evidence_id"] in ids]} for c in contra]
    return _save(pid, "deep", text, cites, item.get("model"), item["status"], claims=claims,
                 limitations=item.get("limitations", []) + _integrity_notes(cites), contradictions=contradictions)


def _integrity_notes(cites: list[dict]) -> list[str]:
    """A cited source with a retraction or expression of concern on record (from the last Crossref check)."""
    out = []
    with dbm.SessionLocal() as s:
        for did in dict.fromkeys(c["document_id"] for c in cites):
            d = s.get(Document, did)
            for u in ((d and d.integrity) or {}).get("updates", []):
                if u["kind"] in ("retraction", "concern"):
                    what = "was retracted" if u["kind"] == "retraction" else "has an expression of concern"
                    out.append(f"{d.filename} {what}" + (f" ({u['date']})" if u.get("date") else "")
                               + "; treat what it says with caution.")
                    break
    return out


FACT_TEXT = {"supported": "The searched sources support this claim.",
             "contradicted": "The searched sources contradict this claim.",
             "mixed": "The searched sources disagree: some support this claim and some contradict it.",
             "insufficient": "There is not enough evidence in the searched sources to judge this claim."}


def _fact_result(pid: str, item: dict) -> dict:
    _, cites = rag.renumber("", item["citations"], also=[e["evidence_id"] for e in item["evidence"]])
    ids = {c["evidence_id"]: c["n"] for c in cites}
    evidence = [{"citation": ids[e["evidence_id"]], "relation": e["relation"], "rationale": e["rationale"]}
                for e in item["evidence"] if e["evidence_id"] in ids]
    return _save(pid, "fact_check", FACT_TEXT[item["verdict"]], cites, item.get("model"), item["status"],
                 limitations=item["limitations"] + _integrity_notes(cites), verdict=item["verdict"], evidence=evidence)


@api.post("/research", status_code=201)
def start_research(body: ResearchIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    p = own_project(db, user, body.project_id)
    for did in body.document_ids or []:
        own_doc(db, user, did)
    providers = body.providers if body.providers is not None else (ACADEMIC if body.mode == "academic" else [])
    if body.mode == "academic":
        providers = [x for x in providers if x != "web"]
        if not providers:
            raise HTTPException(422, "Academic research needs at least one paper source.")
    if not providers and not db.query(Document).filter_by(project_id=p.id).filter(Document.status != "failed").first():
        raise HTTPException(409, "This project has no documents yet. Upload a file or choose paper or web sources.")
    r = ResearchRun(project_id=p.id, user_id=user.id, question=body.question.strip(), document_ids=body.document_ids or None,
                    options={"mode": body.mode, "providers": list(dict.fromkeys(providers)),
                             "filters": body.filters.model_dump()})
    if body.mode == "fact_check":  # nothing to plan: run straight away
        r.plan, r.status = [], "running"
    db.add(r)
    db.add(Message(project_id=p.id, role="user", mode=body.mode if body.mode == "fact_check" else "deep", content=r.question))
    db.commit()
    if body.mode == "fact_check":
        _cancels[r.id] = cancel = threading.Event()
        threading.Thread(target=_research_job, args=(r.id, cancel), daemon=True).start()
    else:
        threading.Thread(target=_plan_job, args=(r.id, r.question), daemon=True).start()
    return run_out(r)


@api.get("/projects/{pid}/research")
def list_runs(pid: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    own_project(db, user, pid)
    rs = db.query(ResearchRun).filter_by(project_id=pid).order_by(ResearchRun.created_at.desc()).limit(100).all()
    return {"items": [run_out(r) for r in rs]}


@api.get("/research/{rid}")
def get_run(rid: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    return run_out(own_run(db, user, rid))


@api.post("/research/{rid}/approve")
def approve_plan(rid: str, body: PlanIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    """Run the (edited) plan. Also re-runs a cancelled, failed or interrupted run from its saved plan."""
    r = own_run(db, user, rid)
    if r.status in ACTIVE_RUN or r.status == "completed" or r.plan is None:
        raise HTTPException(409, f"This run is {r.status.replace('_', ' ')}; its plan can't be approved now.")
    r.plan, r.status, r.events, r.result, r.error = body.subquestions, "running", [], None, ""
    db.commit()
    _cancels[rid] = cancel = threading.Event()
    threading.Thread(target=_research_job, args=(rid, cancel), daemon=True).start()
    return run_out(r)


@api.post("/research/{rid}/cancel")
def cancel_run(rid: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    r = own_run(db, user, rid)
    if r.status in ACTIVE_RUN or r.status == "awaiting_approval":
        r.status = "cancelled"
        db.commit()
        if ev := _cancels.get(rid):
            ev.set()  # the worker stops before its next step
    return run_out(r)


@api.get("/research/{rid}/events")
async def research_events(rid: str, req: Request, after: int = 0, user: User = Depends(current_user),
                          db: DB = Depends(get_db)):
    """Progress events from index `after` (or Last-Event-ID), then run.status whenever the status changes.
    Events live in the database, so a reload or a second tab picks up where it left off."""
    own_run(db, user, rid)
    sent = max(after, int(req.headers.get("last-event-id") or 0))

    async def gen():
        nonlocal sent
        last = None
        for _ in range(7200):  # ~1 hour; EventSource reconnects with Last-Event-ID after that
            with dbm.SessionLocal() as s:
                r = s.get(ResearchRun, rid)
            if r is None:
                return
            evs = r.events or []
            if sent > len(evs):  # the run was re-approved and its event list restarted
                sent = 0
            for e in evs[sent:]:
                sent += 1
                yield sse(sent, "research.progress", e)
            if r.status != last:
                last = r.status
                yield f"event: run.status\ndata: {json.dumps(run_out(r), default=str)}\n\n"
                if r.status not in ACTIVE_RUN:
                    return
            else:
                yield ": heartbeat\n\n"
            await asyncio.sleep(0.5)

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache, no-transform"})


# ---------- literature review: paper comparison table (MS §5.7, API §10 evidence-table) ----------
class ExtractIn(BaseModel):
    document_ids: list[str] | None = Field(default=None, max_length=50)  # None: every ready document not yet extracted
    redo: bool = False


def _extract_job(pid: str, doc_ids: list[str], allow_cloud: bool) -> None:
    for did in doc_ids:  # one at a time: the local model handles one request well, not ten
        with dbm.SessionLocal() as s:
            title = s.get(Document, did).filename
        try:
            fields = ai_engine.extract_paper(pid, did, title, allow_cloud=allow_cloud)
            out = {"status": "done", "fields": fields}
        except Exception:
            out = {"status": "failed", "error": "Extraction failed. Check that Ollama is running, then try again."}
        with dbm.SessionLocal() as s:
            if d := s.get(Document, did):  # the document may have been deleted meanwhile
                d.extraction = out
                s.commit()


@api.post("/projects/{pid}/evidence-table", status_code=202)
def extract_table(pid: str, body: ExtractIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    """Extract method, dataset, sample size, results and limitations from each document, with the passage
    each value comes from. Runs in the background; poll GET."""
    p = own_project(db, user, pid)
    q = db.query(Document).filter_by(project_id=p.id, status="ready")
    if body.document_ids is not None:
        q = q.filter(Document.id.in_(body.document_ids))
    todo = [d for d in q if body.redo or not d.extraction or d.extraction.get("status") == "failed"]
    todo = [d for d in todo if (d.extraction or {}).get("status") != "running"]
    for d in todo:
        d.extraction = {"status": "running"}
    db.commit()
    if todo:
        threading.Thread(target=_extract_job, args=(p.id, [d.id for d in todo], p.allow_cloud_for_documents),
                         daemon=True).start()
    return {"started": len(todo)}


@api.get("/projects/{pid}/evidence-table")
def get_table(pid: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    own_project(db, user, pid)
    ds = db.query(Document).filter_by(project_id=pid, status="ready").order_by(Document.created_at).all()
    return {"items": [doc_out(d) | {"extraction": d.extraction} for d in ds]}


# ---------- reference library (MS §5.9, API §9 /projects/{pid}/references) ----------
_DUP_REASON = {"doi": "Same DOI", "arxiv": "Same arXiv paper (another version)", "title": "Same title", "url": "Same link"}


def _title(d: Document) -> str:
    return d.filename if d.source else d.filename.rsplit(".", 1)[0]


def _duplicates(docs: list[Document]) -> dict[str, tuple[str, str]]:
    """doc id -> (earlier doc id, reason) for sources that are the same work: same DOI, arXiv id (any version),
    link or title, or a nearly identical title (e.g. a preprint and its published version with a reworded
    subtitle). Identical files are already refused at upload (same SHA-256)."""
    import difflib
    import re
    ident = {d.id: discovery.keys({"doi": (d.source or {}).get("doi"), "url": (d.source or {}).get("url"), "title": _title(d)})
             for d in docs}
    norm = {d.id: re.sub(r"\W+", " ", _title(d).lower()).strip() for d in docs}
    out = {}
    for i, d in enumerate(docs):
        for o in docs[:i]:
            if same := ident[o.id] & ident[d.id]:
                out[d.id] = (o.id, _DUP_REASON[min(same).split(":", 1)[0]])
                break
            a, b = norm[o.id], norm[d.id]
            if min(len(a), len(b)) >= 20 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.9:
                out[d.id] = (o.id, "Nearly the same title")
                break
    return out

def _library(db: DB, pid: str) -> list[Document]:
    return db.query(Document).filter_by(project_id=pid, status="ready").order_by(Document.created_at).all()


@api.get("/projects/{pid}/references")
def references(pid: str, style: Literal["apa", "ieee"] = "apa", user: User = Depends(current_user), db: DB = Depends(get_db)):
    """Every processed source of the project as a formatted reference, with missing metadata, how many completed
    runs cite it, and possible duplicates (same DOI or title, e.g. an upload that was also found online)."""
    own_project(db, user, pid)
    docs = _library(db, pid)
    cited: dict[str, int] = {}
    for (res,) in db.query(ResearchRun.result).filter_by(project_id=pid, status="completed"):
        for did in {c["document_id"] for c in (res or {}).get("citations", [])}:
            cited[did] = cited.get(did, 0) + 1
    dups = _duplicates(docs)
    out = []
    for d in docs:
        dup = dups.get(d.id)
        out.append({"document_id": d.id, "title": d.filename, "kind": d.kind, "source": d.source,
                    "reference": export.reference({"document_id": d.id, "filename": d.filename}, d, style),
                    "missing": export.missing(d), "cited_in": cited.get(d.id, 0),
                    "duplicate_of": dup and dup[0], "duplicate_reason": dup and dup[1], "integrity": d.integrity})
    return {"items": out}


@api.get("/projects/{pid}/references/export")
def export_references(pid: str, format: Literal["bib", "ris"] = "bib", user: User = Depends(current_user),
                      db: DB = Depends(get_db)):
    p = own_project(db, user, pid)
    docs = {d.id: d for d in _library(db, pid)}
    cites = [{"document_id": d.id, "filename": d.filename} for d in docs.values()]
    data = (export.bibtex if format == "bib" else export.ris)(cites, docs).encode()
    return Response(data, media_type=export.MEDIA[format],
                    headers={"Content-Disposition": f'attachment; filename="{export.filename(p.name, format)}"'})


# ---------- literature review: screening, themes and gaps, retraction checks (workflow §9, §10) ----------
Criterion = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=300)]


class CriteriaIn(BaseModel):
    inclusion: list[Criterion] = Field(min_length=1, max_length=20)
    exclusion: list[Criterion] = Field(default=[], max_length=20)


class ScreenIn(BaseModel):
    redo: bool = False  # screen again the documents the model already decided (never your own decisions)


class DecisionIn(BaseModel):
    decision: Literal["include", "exclude", "unsure"] | None  # None: clear your decision
    reason: str = Field(default="", max_length=500)


class ReviewIn(BaseModel):
    document_ids: list[str] | None = Field(default=None, max_length=100)


def _screen_pool(db: DB, pid: str) -> tuple[list[Document], dict]:
    docs = _library(db, pid)
    dups = _duplicates(docs)
    return [d for d in docs if d.id not in dups], dups


def _prisma(db: DB, pid: str) -> dict:
    """Counts for a PRISMA-style flow: identified -> duplicates removed -> screened -> excluded / included."""
    every = db.query(Document).filter_by(project_id=pid).all()
    docs = _library(db, pid)
    pool, dups = _screen_pool(db, pid)
    dec = [(d.screening or {}).get("decision") for d in pool]
    reasons: dict[str, int] = {}
    for d in pool:
        if (d.screening or {}).get("decision") == "exclude":
            r = d.screening.get("criterion") or d.screening.get("reason") or "No reason given"
            reasons[r] = reasons.get(r, 0) + 1
    by = {"databases": sum(d.kind == "paper" for d in every), "web": sum(d.kind == "web" for d in every)}
    by["uploads"] = len(every) - by["databases"] - by["web"]
    return {"identified": len(every), "identified_by": by, "not_retrieved": len(every) - len(docs),
            "duplicates": len(dups), "screened": len(pool), "excluded": dec.count("exclude"), "excluded_by": reasons,
            "included": dec.count("include"), "unsure": dec.count("unsure"), "not_screened": dec.count(None)}


@api.put("/projects/{pid}/criteria")
def set_criteria(pid: str, body: CriteriaIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    """Save the review's inclusion and exclusion criteria. The model's earlier screening decisions were made
    against the old criteria, so they are cleared; your own decisions stay."""
    p = own_project(db, user, pid)
    p.criteria = body.model_dump()
    for d in db.query(Document).filter_by(project_id=pid):
        if (d.screening or {}).get("by") == "model":
            d.screening = None
    db.commit()
    return p.criteria


def _screen_job(pid: str, doc_ids: list[str], criteria: dict, allow_cloud: bool) -> None:
    for did in doc_ids:  # one at a time, like the comparison table: the local model handles one request well
        with dbm.SessionLocal() as s:
            title = s.get(Document, did).filename
        try:
            out = {**ai_engine.screen_document(pid, did, title, criteria["inclusion"], criteria["exclusion"], allow_cloud),
                   "by": "model"}
        except Exception:
            out = {"status": "failed", "decision": None, "error": "Screening failed. Check that Ollama is running."}
        with dbm.SessionLocal() as s:
            d = s.get(Document, did)
            if d and (d.screening or {}).get("status") == "running":  # not deleted or decided by you meanwhile
                d.screening = out
                s.commit()


@api.post("/projects/{pid}/screening", status_code=202)
def start_screening(pid: str, body: ScreenIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    """Model screening of every non-duplicate source against the criteria, in the background. Your own
    decisions are never overwritten."""
    p = own_project(db, user, pid)
    if not p.criteria:
        raise HTTPException(409, "Add inclusion criteria first.")
    pool, _ = _screen_pool(db, pid)
    todo = [d for d in pool if (d.screening or {}).get("by") != "user" and (d.screening or {}).get("status") != "running"
            and (body.redo or not d.screening or d.screening.get("status") == "failed")]
    for d in todo:
        d.screening = {"status": "running", "decision": None}
    db.commit()
    if todo:
        threading.Thread(target=_screen_job, args=(pid, [d.id for d in todo], p.criteria, p.allow_cloud_for_documents),
                         daemon=True).start()
    return {"started": len(todo)}


@api.patch("/documents/{did}/screening")
def decide(did: str, body: DecisionIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    """Your decision for one source; it overrides the model's and is kept when screening runs again."""
    d = own_doc(db, user, did)
    d.screening = None if body.decision is None else {
        "decision": body.decision, "reason": body.reason.strip(), "criterion": "", "by": "user",
        "model": d.screening if (d.screening or {}).get("by") == "model" else (d.screening or {}).get("model")}
    db.commit()
    return {"screening": d.screening}


@api.get("/projects/{pid}/screening")
def get_screening(pid: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    p = own_project(db, user, pid)
    docs = _library(db, pid)
    dups = _duplicates(docs)
    return {"criteria": p.criteria, "prisma": _prisma(db, pid),
            "items": [doc_out(d) | {"screening": d.screening, "duplicate_of": dups.get(d.id, (None,))[0],
                                    "duplicate_reason": dups.get(d.id, (None, None))[1]} for d in docs]}


def _review_job(pid: str, doc_ids: list[str], allow_cloud: bool) -> None:
    try:
        out = {"status": "done", **ai_engine.review_themes(pid, doc_ids, allow_cloud), "built_at": dbm.now().isoformat()}
    except Exception:
        out = {"status": "failed", "error": "Finding themes failed. Check that Ollama is running, then try again."}
    with dbm.SessionLocal() as s:
        if p := s.get(Project, pid):
            p.review = out
            s.commit()


@api.post("/projects/{pid}/review", status_code=202)
def start_review(pid: str, body: ReviewIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    """Themes across sources and the gaps between them. Uses the included sources once screening has included
    any, otherwise every non-duplicate source."""
    p = own_project(db, user, pid)
    if (p.review or {}).get("status") == "running":
        raise HTTPException(409, "Themes are already being found.")
    pool, _ = _screen_pool(db, pid)
    if body.document_ids is not None:
        pool = [d for d in pool if d.id in set(body.document_ids)]
    elif included := [d for d in pool if (d.screening or {}).get("decision") == "include"]:
        pool = included
    if len(pool) < 2:
        raise HTTPException(409, "Themes need at least two sources. Include another one in screening."
                            if body.document_ids is None and len(pool) == 1 and len(_screen_pool(db, pid)[0]) > 1
                            else "Themes need at least two sources.")
    p.review = {"status": "running", "sources": len(pool)}
    db.commit()
    threading.Thread(target=_review_job, args=(pid, [d.id for d in pool], p.allow_cloud_for_documents), daemon=True).start()
    return {"review": p.review}


@api.get("/projects/{pid}/review")
def get_review(pid: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    return {"review": own_project(db, user, pid).review}


def _integrity_job(doc_ids: list[str]) -> None:
    import external_apis
    for did in doc_ids:
        with dbm.SessionLocal() as s:
            doi = ((s.get(Document, did).source) or {}).get("doi")
        try:
            out = {"checked_at": dbm.now().isoformat(), "updates": external_apis.updates(doi)}
        except Exception as e:  # network or Crossref error: say so, never report "no retraction"
            out = {"checked_at": dbm.now().isoformat(), "error": f"Crossref check failed ({type(e).__name__})."}
        with dbm.SessionLocal() as s:
            if d := s.get(Document, did):
                d.integrity = out
                s.commit()


@api.post("/projects/{pid}/integrity", status_code=202)
def check_integrity(pid: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    """Check every source with a DOI against Crossref for retractions, corrections and expressions of concern
    (publisher notices and Retraction Watch). Only DOIs leave the server, never document text."""
    own_project(db, user, pid)
    todo = [d for d in _library(db, pid) if (d.source or {}).get("doi") and (d.integrity or {}).get("status") != "running"]
    for d in todo:
        d.integrity = {"status": "running"}
    db.commit()
    if todo:
        threading.Thread(target=_integrity_job, args=([d.id for d in todo],), daemon=True).start()
    return {"started": len(todo)}


# ---------- report export (MS §5.15, API §11) ----------
@api.get("/research/{rid}/export")
def export_run(rid: str, format: Literal["md", "html", "pdf", "docx", "bib", "ris"] = "md",
               style: Literal["apa", "ieee"] = "apa", user: User = Depends(current_user), db: DB = Depends(get_db)):
    """The run's verified report with claim checks, contradictions, limitations and references, or its
    references alone as BibTeX/RIS. Built from saved data only: nothing is re-generated by a model."""
    r = own_run(db, user, rid)
    if r.status != "completed" or not r.result:
        raise HTTPException(409, "Only a completed research run can be exported.")
    ids = {c["document_id"] for c in r.result.get("citations", [])}
    docs = {d.id: d for d in db.query(Document).filter(Document.id.in_(ids))} if ids else {}
    data, media, ext = export.render(r, docs, format, style)
    name = export.filename(r.question, ext)
    how = "inline" if format == "html" else "attachment"  # html is the on-screen preview
    return Response(data, media_type=media, headers={"Content-Disposition": f'{how}; filename="{name}"'})


# ---------- usage ----------
@api.get("/usage")
def usage(user: User = Depends(current_user), db: DB = Depends(get_db)):
    today = datetime.combine(datetime.now(timezone.utc).date(), time.min, tzinfo=timezone.utc)
    rows = db.query(Usage.provider, Usage.kind, func.count(), func.sum(Usage.approx_tokens)) \
        .filter(or_(Usage.user_id == user.id, Usage.user_id.is_(None)), Usage.created_at >= today).group_by(Usage.provider, Usage.kind).all()
    cloud_today = sum(c for prov, kind, c, _ in rows if prov == "cloud")
    return {"today": [{"provider": p, "kind": k, "requests": c, "approx_tokens": t or 0} for p, k, c, t in rows],
            "gemini": {"configured": bool(gw.GEMINI_API_KEY), "model": gw.CLOUD_MODEL,
                       "requests_today": cloud_today, "daily_limit": config.GEMINI_DAILY_LIMIT},
            "local": {"model": gw.LOCAL_MODEL, "embed_model": ai_engine.config.EMBED_MODEL}}


@api.get("/health/live")
def live():
    return {"status": "ok"}


app.include_router(api)
