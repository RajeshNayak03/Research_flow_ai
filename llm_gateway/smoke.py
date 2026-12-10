"""Live check on your laptop: python -m llm_gateway.smoke  (run from the repo root, Ollama running).
Prints which model answered each call and what the academic APIs return."""
import asyncio

import external_apis
import llm_gateway
from llm_gateway import config

msg = [{"role": "user", "content": "In one sentence, what is retrieval-augmented generation?"}]
print("Route (public):", llm_gateway.targets())
print("Route (private upload):", llm_gateway.targets(private=True))
for private in (False, True):
    try:
        c = llm_gateway.complete_with_meta(msg, purpose="answer", private=private)
        print(f"\nprivate={private} -> {c.provider} {c.model} fallback={c.fallback} {c.fallback_reason}\n  {c.text}\n  {c.usage}")
    except llm_gateway.ModelUnavailable as e:
        print(f"\nprivate={private} -> no model: {e}")


async def stream():
    async for ev in llm_gateway.astream(msg):
        print(ev["text"] if ev["type"] == "delta" else f"\n[{ev}]", end="", flush=True)

asyncio.run(stream())
r = external_apis.search("retrieval augmented generation", providers=list(external_apis.PROVIDERS), limit=3)
print("\n\nAcademic/web:", r["counts"], r["errors"])
for x in r["results"][:5]:
    print(" -", x["source"], x["year"], x["title"], x["doi"] or x["url"])
print("\nLOCAL_MODEL =", config.LOCAL_MODEL, "(must match a name from `ollama list`)")
