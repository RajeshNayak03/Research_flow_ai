import asyncio
import hashlib
import json
from contextlib import asynccontextmanager
from datetime import datetime, time, timezone
import queue
import threading
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.concurrency import iterate_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, or_
from sqlalchemy.orm import Session as DB

from . import config  # first: puts ai_engine and the repo root on sys.path
import ai_engine
import llm_gateway.config as gw

from . import db as dbm, ingest, llm, rag
from .auth import check_password, current_user, end_session, hash_password, start_session
from .db import Chunk, Document, Message, Project, Usage, User, get_db

TERMINAL = {"ready", "failed"}


@asynccontextmanager
async def lifespan(_: FastAPI):
    if dbm.engine is None:
        dbm.init()
    llm.install_usage_sink()
    with dbm.SessionLocal() as db:  # uploads interrupted by a restart can't resume; say so instead of hanging
        db.query(Document).filter(Document.status.notin_(TERMINAL)).update(
            {"status": "failed", "error": "Interrupted by a server restart. Upload again."})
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
    mode: Literal["quick", "document", "deep"] = "quick"
    document_ids: list[str] | None = None


def user_out(u: User):
    return {"id": u.id, "email": u.email, "name": u.name, "created_at": u.created_at}


def project_out(p: Project, db: DB):
    n = db.query(func.count(Document.id)).filter_by(project_id=p.id).scalar()
    return {"id": p.id, "name": p.name, "description": p.description, "created_at": p.created_at,
            "allow_cloud_for_documents": p.allow_cloud_for_documents, "document_count": n}


def doc_out(d: Document):
    return {k: getattr(d, k) for k in ("id", "project_id", "filename", "kind", "size", "status", "error", "pages",
                                       "chunks", "created_at")}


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

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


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
    if body.mode in ("document", "deep") and not has_docs:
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
            if body.mode == "deep" and has_docs:
                async for chunk in _deep(p.id, body, allow_cloud, ev):
                    yield chunk
            elif has_docs:
                async for chunk in _grounded(p.id, body, allow_cloud, ev):
                    yield chunk
            else:
                async for chunk in _general(user.id, p.id, body, ev):
                    yield chunk
        except llm.ModelUnavailable as e:
            yield ev("job.failed", {"error": f"No model available: {e}"})
        except Exception:
            yield ev("job.failed", {"error": "Something went wrong while answering. Check that Ollama is running, then try again."})

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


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


async def _deep(pid, body, allow_cloud, ev):
    """Deep research: ai_engine plans, retrieves per sub-question, verifies claims. Its events stream as progress."""
    q: queue.Queue = queue.Queue()

    def run():
        try:
            q.put(("result", ai_engine.run_research(pid, body.message, on_event=lambda e: q.put(("event", e)),
                                                    allow_cloud=allow_cloud, doc_ids=body.document_ids)))
        except Exception as e:  # surfaced to the client below
            q.put(("error", e))

    threading.Thread(target=run, daemon=True).start()
    while True:
        kind, item = await asyncio.to_thread(q.get)
        if kind == "event":
            if item.get("type") != "done":
                yield ev("research.progress", item)
            continue
        if kind == "error":
            raise item
        text, cites = rag.renumber(item["answer"] or "", item["citations"])
        if item["status"] == "insufficient_evidence" and not text:
            text = "I couldn't find enough evidence in your documents to answer this."
        ids = {c["evidence_id"]: c["n"] for c in cites}
        claims = [{"text": rag.renumber(c["text"], item["citations"])[0], "verdict": c["verdict"], "reason": c.get("reason", ""),
                   "citations": [ids[i] for i in c.get("evidence_ids", []) if i in ids]} for c in item.get("claims", [])]
        yield ev("report.delta", {"text": text})
        yield ev("job.completed", _save(pid, body.mode, text, cites, item.get("model"), item["status"],
                                        claims=claims, limitations=item.get("limitations", [])))
        return


def _save(pid, mode, answer, cites, meta, status, claims=None, limitations=None) -> dict:
    meta = meta or {}
    with dbm.SessionLocal() as s:
        m = Message(project_id=pid, role="assistant", mode=mode, content=answer, citations=cites,
                    model=meta.get("model") or "", provider=meta.get("provider") or "", fallback=bool(meta.get("fallback")))
        s.add(m); s.commit()
        # status: answered | uncited (no valid citation: not grounded) | insufficient_evidence | general | completed | partial
        return {"message_id": m.id, "answer": answer, "citations": cites, "model": m.model, "provider": m.provider,
                "fallback": m.fallback, "fallback_reason": meta.get("fallback_reason") or "", "status": status,
                "claims": claims or [], "limitations": limitations or []}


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
