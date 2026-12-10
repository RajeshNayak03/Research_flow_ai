import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
CLOUD_MODEL = os.getenv("CLOUD_MODEL", "gemini/gemini-flash-latest")
GEMINI_DAILY_LIMIT = int(os.getenv("GEMINI_DAILY_LIMIT", "250"))
LOCAL_MODEL = os.getenv("LOCAL_MODEL", "ollama/qwen3:8b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "ollama/bge-m3")
OLLAMA_BASE = os.getenv("OLLAMA_BASE", "http://localhost:11434")
DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
SESSION_DAYS = 14
