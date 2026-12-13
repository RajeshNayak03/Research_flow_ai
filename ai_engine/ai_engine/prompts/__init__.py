"""Prompt templates, one versioned text file each (workflow Appendix A: ai_engine/prompts; §17 trace prompt versions).

Edit a prompt by editing its .txt file. `VERSION` is a short hash of every prompt, recorded with evaluation
results and research reports so a result can be traced to the exact prompts that produced it."""
import hashlib
from functools import cache
from pathlib import Path

HERE = Path(__file__).parent


@cache
def get(name: str) -> str:
    """The template text; the file's final newline is not part of it. Placeholders use str.format."""
    return (HERE / f"{name}.txt").read_text(encoding="utf-8").removesuffix("\n")


def versions() -> dict[str, str]:
    return {p.stem: hashlib.sha256(p.read_bytes()).hexdigest()[:10] for p in sorted(HERE.glob("*.txt"))}


VERSION = hashlib.sha256("".join(f"{k}:{v}" for k, v in versions().items()).encode()).hexdigest()[:10]
