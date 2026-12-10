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
os.environ.setdefault("RF_DATA_DIR", str(DATA_DIR))  # ai_engine keeps its Qdrant index next to our database
GEMINI_DAILY_LIMIT = int(os.getenv("GEMINI_DAILY_LIMIT", "250"))
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
SESSION_DAYS = 14
