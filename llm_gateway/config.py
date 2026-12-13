"""Settings, read from backend/.env (same variable names the backend uses, so one .env drives both)."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / "backend" / ".env")
except ImportError:  # python-dotenv is in backend/requirements.txt; plain env vars still work without it
    pass

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
CLOUD_MODEL = os.getenv("CLOUD_MODEL", "gemini/gemini-flash-latest")
CLOUD_LIGHT_MODEL = os.getenv("CLOUD_LIGHT_MODEL", "gemini/gemini-flash-lite-latest")
LOCAL_MODEL = os.getenv("LOCAL_MODEL", "ollama_chat/qwen3:8b")  # ollama_chat/: litellm's ollama/ route breaks JSON mode
OLLAMA_BASE = os.getenv("OLLAMA_BASE", "http://localhost:11434")
# Ollama's default context (2-4k tokens) silently cuts the start of long evidence prompts, system rules included.
LOCAL_NUM_CTX = int(os.getenv("LOCAL_NUM_CTX", "8192"))
CLOUD_TIMEOUT = float(os.getenv("CLOUD_TIMEOUT", "20"))
LOCAL_TIMEOUT = float(os.getenv("LOCAL_TIMEOUT", "180"))  # Qwen 8B on a 6 GB laptop GPU is slow on long prompts
CLOUD_RETRIES = int(os.getenv("CLOUD_RETRIES", "1"))  # 2 tries x 20s: an overloaded Gemini falls back to Qwen in ~40s
# Cap on a JSON reply's length: a local model can loop on JSON output forever (one ran past 12k tokens on 2026-12-11)
JSON_MAX_TOKENS = int(os.getenv("JSON_MAX_TOKENS", "2048"))
# PII redaction (workflow 3B): when a project lets cloud AI read its documents, emails, phone numbers, card and ID
# numbers in the prompt are masked before it leaves for Gemini. The local model always sees the original text.
PII_REDACT = os.getenv("PII_REDACT", "true").lower() != "false"
