import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / "backend" / ".env")
# llm_gateway/ and ai_engine/ are folders of this repo, not installed packages. ai_engine/ goes first so
# `import ai_engine` finds the real package (ai_engine/ai_engine), not the outer folder as a namespace.
sys.path[:0] = [str(ROOT / "ai_engine"), str(ROOT)]

DATA_DIR = Path(os.getenv("DATA_DIR", str(ROOT / "backend" / "data")))
os.environ.setdefault("RF_DATA_DIR", str(DATA_DIR))
# Off-by-default switches for the production stack (workflow §14); each is used only when its variable is set.
# PostgreSQL: e.g. postgresql+psycopg://user:pass@db/researchflow. Then the schema comes from Alembic migrations.
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{DATA_DIR / 'researchflow.db'}"
QUEUE = os.getenv("RF_QUEUE", "thread")  # thread | celery (needs REDIS_URL and a running worker: see backend/README.md)
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
NEO4J_URL, NEO4J_USER, NEO4J_PASSWORD = os.getenv("NEO4J_URL"), os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", "")
CLAMAV = os.getenv("CLAMAV_HOST")  # host or host:port of clamd (default port 3310); uploads are refused if it can't scan
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")
LANGFUSE_KEYS = (os.getenv("LANGFUSE_PUBLIC_KEY"), os.getenv("LANGFUSE_SECRET_KEY"))  # ai_engine keeps its Qdrant index next to our database
GEMINI_DAILY_LIMIT = int(os.getenv("GEMINI_DAILY_LIMIT", "250"))
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
SESSION_DAYS = 14

# Email (D-22): Mailpit locally (SMTP on localhost:1025, inbox at http://localhost:8025). Without SMTP_HOST, mails are
# written to DATA_DIR/outbox.log instead, so verification and reset links still work on one machine.
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
MAIL_FROM = os.getenv("MAIL_FROM", "ResearchFlow <no-reply@researchflow.local>")
APP_URL = os.getenv("APP_URL", "http://localhost:3000").rstrip("/")
# Per-user daily quotas (workflow §14): research runs, chat questions, and megabytes uploaded or fetched.
QUOTA_RUNS_PER_DAY = int(os.getenv("QUOTA_RUNS_PER_DAY", "40"))
QUOTA_CHATS_PER_DAY = int(os.getenv("QUOTA_CHATS_PER_DAY", "300"))
QUOTA_UPLOAD_MB_PER_DAY = int(os.getenv("QUOTA_UPLOAD_MB_PER_DAY", "500"))
