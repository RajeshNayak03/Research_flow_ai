import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from . import config


def now() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    name: Mapped[str] = mapped_column(String, default="")
    password_hash: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    email_verified: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)  # unused since D-36
    # TOTP (RFC 6238) second factor: the base32 secret is set at setup, used only once enabled.
    totp_secret: Mapped[str | None] = mapped_column(String, nullable=True)
    totp_enabled: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)


class Session(Base):
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Token(Base):
    """Unused since email links left scope (D-36); kept so existing databases need no migration."""
    __tablename__ = "tokens"
    token_hash: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    purpose: Mapped[str] = mapped_column(String)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AuditEvent(Base):
    """Security-relevant actions (sign-ins, deletions, exports, privacy and MFA changes). Deleted with the account."""
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    action: Mapped[str] = mapped_column(String)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    ip: Mapped[str] = mapped_column(String, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(Text, default="")
    # D-32: off by default, so uploaded text only ever goes to the local model.
    allow_cloud_for_documents: Mapped[bool] = mapped_column(Boolean, default=False)
    # Literature review (workflow §9): themes and gaps job, and the screening criteria {inclusion, exclusion}.
    review: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    criteria: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Knowledge-graph build: {"status": running|done|failed, "done", "total", "error", "built_at"}; None = never built.
    graph_status: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String)
    kind: Mapped[str] = mapped_column(String)  # pdf | docx | txt | code (uploads) | paper | web (source discovery)
    size: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String, index=True)
    status: Mapped[str] = mapped_column(String, default="queued")  # queued|parsing|embedding|ready|failed
    error: Mapped[str] = mapped_column(Text, default="")
    pages: Mapped[int] = mapped_column(Integer, default=0)
    chunks: Mapped[int] = mapped_column(Integer, default=0)
    # Provenance of a fetched paper or web result (None for uploads): provider, url, doi, authors, year, venue,
    # is_preprint, peer_reviewed, license, full_text, query, retrieved_at, keys. See ai_engine/discovery.py.
    source: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Comparison-table row (MS §5.7): {"status": running|done|failed, "fields": {method, dataset, sample_size, results,
    # limitations: {value, evidence} | None}, "error"}. None until extraction is asked for.
    extraction: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # {decision: include|exclude|unsure, criterion, reason, evidence, by: model|user, status?: running|failed}
    screening: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Crossref retraction/correction check: {checked_at, updates: [...]} or {checked_at, error}
    integrity: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Scanned pages read with OCR: {"pages": [n, ...], "mean_confidence": 0-100, "low_confidence_pages": [n, ...]}.
    # None when every page had a text layer.
    ocr: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Versions: an upload with the same file name but new content replaces the earlier document once it is ready.
    # The earlier one becomes status "superseded": out of search, still openable from old citations.
    replaces: Mapped[str | None] = mapped_column(String, nullable=True)
    version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # PDF figures, tables and numbered equations: {page: [{kind, label, caption, bbox}]} (bbox in PDF points)
    regions: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Chunk(Base):
    __tablename__ = "chunks"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    page: Mapped[int] = mapped_column(Integer)
    idx: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    ocr_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)  # page read with OCR: mean word confidence


class Note(Base):
    """A note or bookmark in a project. target: what it is attached to, e.g. {type: passage, document_id, page,
    char_start, char_end, text}, {type: run, run_id} or {type: document, document_id}; None for a free note."""
    __tablename__ = "notes"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String, default="note")  # note | bookmark
    text: Mapped[str] = mapped_column(Text, default="")
    target: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class Feedback(Base):
    """Rating of an answer or a research report, with an optional comment (workflow §16 continuous improvement)."""
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    target_type: Mapped[str] = mapped_column(String)  # message | run
    target_id: Mapped[str] = mapped_column(String, index=True)
    rating: Mapped[int] = mapped_column(Integer)  # 1 helpful, -1 not helpful
    reasons: Mapped[list] = mapped_column(JSON, default=list)  # e.g. wrong citation, missing source, not relevant
    comment: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MemoryFact(Base):
    """Long-term project memory: things the user asked to remember (topic, scope, preferences). Used to interpret
    questions, never as evidence; the user can see, edit and delete every one."""
    __tablename__ = "memory_facts"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Message(Base):
    __tablename__ = "messages"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String)  # user | assistant
    mode: Mapped[str] = mapped_column(String, default="quick")
    content: Mapped[str] = mapped_column(Text)
    citations: Mapped[list] = mapped_column(JSON, default=list)
    model: Mapped[str] = mapped_column(String, default="")
    provider: Mapped[str] = mapped_column(String, default="")  # cloud | local
    fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    # Conversation memory (workflow §11): False once the user removes the turn from memory. None (older rows) = in memory.
    in_memory: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ResearchRun(Base):
    """A deep research job: planning -> awaiting_approval -> running -> completed | failed | cancelled."""
    __tablename__ = "research_runs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    question: Mapped[str] = mapped_column(Text)
    document_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    options: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # mode, providers, source filters
    status: Mapped[str] = mapped_column(String, default="planning")
    plan: Mapped[list | None] = mapped_column(JSON, nullable=True)  # sub-questions; None until the planner answers
    events: Mapped[list] = mapped_column(JSON, default=list)  # progress events of the current attempt, in order
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    versions: Mapped[list | None] = mapped_column(JSON, nullable=True)  # earlier results, saved before each edit
    error: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class GraphEntity(Base):
    """A node of the project's knowledge graph (workflow §11 GraphRAG). key: normalised name, unique per project."""
    __tablename__ = "graph_entities"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    key: Mapped[str] = mapped_column(String)
    name: Mapped[str] = mapped_column(String)
    type: Mapped[str] = mapped_column(String)
    mentions: Mapped[int] = mapped_column(Integer, default=1)


class GraphRelation(Base):
    """An edge, with the passage it was extracted from. Model extractions: unverified, never shown as fact.
    Deleting the document deletes its edges."""
    __tablename__ = "graph_relations"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("graph_entities.id", ondelete="CASCADE"))
    target_id: Mapped[str] = mapped_column(ForeignKey("graph_entities.id", ondelete="CASCADE"))
    label: Mapped[str] = mapped_column(String)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    chunk_id: Mapped[str] = mapped_column(String)  # index passage id, used by graph retrieval
    page: Mapped[int] = mapped_column(Integer)
    passage: Mapped[str] = mapped_column(Text)
    char_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_end: Mapped[int | None] = mapped_column(Integer, nullable=True)


class Dataset(Base):
    """An uploaded table for data analysis (workflow §11). The file is kept; profile is computed on upload."""
    __tablename__ = "datasets"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String)
    kind: Mapped[str] = mapped_column(String)  # csv | xlsx | json
    size: Mapped[int] = mapped_column(Integer)
    profile: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Usage(Base):
    __tablename__ = "usage"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # shortcut: nullable because ai_engine's internal model calls don't carry a user id; fine for a single-user app
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True)
    kind: Mapped[str] = mapped_column(String)  # gateway purpose: answer | plan | rewrite | verify | general
    provider: Mapped[str] = mapped_column(String)
    model: Mapped[str] = mapped_column(String)
    approx_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    ok: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


engine = None
SessionLocal = sessionmaker(expire_on_commit=False)


def init(url: str | None = None) -> None:
    """SQLite (default): create_all, then add new nullable columns to an older file. PostgreSQL: Alembic migrations."""
    global engine
    url = url or config.DATABASE_URL
    if url.startswith("sqlite"):
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        engine = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def _fk(conn, _):  # SQLite ignores ON DELETE CASCADE unless this is on
            conn.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(engine)
        _add_missing_columns()
    else:
        engine = create_engine(url, pool_pre_ping=True)
        migrate(engine)
    SessionLocal.configure(bind=engine)


def migrate(eng) -> None:
    """Bring the database to the latest Alembic revision (backend/migrations)."""
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(config.ROOT / "backend" / "alembic.ini"))
    with eng.begin() as conn:
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")


def _add_missing_columns() -> None:
    """create_all doesn't alter existing tables, so add new nullable columns to an older database file."""
    insp = inspect(engine)
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            have = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name not in have and col.nullable:
                    conn.execute(text(f'ALTER TABLE {table.name} ADD COLUMN "{col.name}" {col.type.compile(engine.dialect)}'))


def get_db():
    with SessionLocal() as db:
        yield db
