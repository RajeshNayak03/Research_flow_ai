"""Load test (workflow §16; NFRs are measured, not assumed: D-25). Simulates users hitting a running app.

    python loadtest.py --url http://localhost:3000 --users 20 --rounds 5
    python loadtest.py --url http://localhost:3000 --users 5 --rounds 2 --ask   # also asks questions (needs models)

Each user signs up, creates a project, then each round lists projects, opens the project and its documents
(and with --ask, asks one question and waits for the full answer). Prints p50/p95/max latency and errors per
request type. It creates throwaway accounts (loadtest-*@example.com): run it against a test stack, not real data.
"""
import argparse
import asyncio
import statistics
import time
import uuid
from collections import defaultdict

import httpx

QUESTION = "What does this project's evidence say about retrieval quality?"


async def user(base: str, rounds: int, ask: bool, times: dict, errors: dict):
    async with httpx.AsyncClient(base_url=base + "/api/v1", timeout=600) as c:
        async def hit(name, method, path, **kw):
            t = time.perf_counter()
            try:
                r = await c.request(method, path, **kw)
                ok = r.status_code < 400
            except httpx.HTTPError:
                r, ok = None, False
            times[name].append(time.perf_counter() - t)
            if not ok:
                errors[name] += 1
            return r

        email = f"loadtest-{uuid.uuid4().hex[:10]}@example.com"
        r = await hit("register", "POST", "/auth/register", json={"email": email, "password": "load-test-pass-1", "name": "Load"})
        if r is None or r.status_code >= 400:
            return
        pid = (await hit("create project", "POST", "/projects", json={"name": "Load test"})).json()["id"]
        for _ in range(rounds):
            await hit("list projects", "GET", "/projects")
            await hit("open project", "GET", f"/projects/{pid}")
            await hit("list documents", "GET", f"/projects/{pid}/documents")
            if ask:
                await hit("ask (full answer)", "POST", "/chat", json={"project_id": pid, "message": QUESTION})


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]


async def main(a):
    times, errors = defaultdict(list), defaultdict(int)
    t0 = time.perf_counter()
    await asyncio.gather(*(user(a.url, a.rounds, a.ask, times, errors) for _ in range(a.users)))
    wall = time.perf_counter() - t0
    total = sum(len(v) for v in times.values())
    print(f"{a.users} users x {a.rounds} rounds against {a.url}: {total} requests in {wall:.1f}s "
          f"({total / wall:.1f} req/s), {sum(errors.values())} errors\n")
    print("| Request | n | p50 ms | p95 ms | max ms | errors |\n|---|---|---|---|---|---|")
    for name, xs in times.items():
        ms = [x * 1000 for x in xs]
        print(f"| {name} | {len(ms)} | {statistics.median(ms):.0f} | {pct(ms, 95):.0f} | {max(ms):.0f} | {errors[name]} |")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:3000")
    ap.add_argument("--users", type=int, default=20)
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--ask", action="store_true", help="also ask one question per round (needs the models)")
    asyncio.run(main(ap.parse_args()))
