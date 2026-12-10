/*
 * Mock API. Function names and event shapes follow the planned REST + SSE contract
 * (GET /projects, GET /documents, GET /research/{id}/events …) so Phase 2 can swap the bodies for fetch() calls.
 */
import { DOCUMENTS, PROJECTS, USAGE, type SourceDoc } from "./mock-data";

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

export async function getProjects() { await wait(250); return PROJECTS; }
export async function getDocuments(projectId?: string): Promise<SourceDoc[]> {
  await wait(250);
  return projectId ? DOCUMENTS.filter((d) => d.projectId === projectId) : DOCUMENTS;
}
export async function getDocument(id: string) { await wait(150); return DOCUMENTS.find((d) => d.id === id) ?? null; }
export async function getUsage() { await wait(200); return USAGE; }

export type RunEventType = "task_started" | "task_failed" | "task_retrying" | "task_completed" | "source_found" | "run_completed";
export interface RunEvent { id: number; type: RunEventType; task?: number; message: string; delayMs: number }

/** Builds the scripted event stream for a plan. failTask (if set) fails once, then retries — to show the failed state. */
export function buildRunEvents(plan: string[], failTask?: number): RunEvent[] {
  const events: Omit<RunEvent, "id">[] = [];
  plan.forEach((step, i) => {
    events.push({ type: "task_started", task: i, message: step, delayMs: 500 });
    if (i === failTask) {
      events.push({ type: "task_failed", task: i, message: "Source API timed out (sample failure)", delayMs: 900 });
      events.push({ type: "task_retrying", task: i, message: "Retrying with backoff (attempt 2 of 3)", delayMs: 700 });
    }
    if (i === 1) events.push({ type: "source_found", task: i, message: "Found 2 relevant sources", delayMs: 600 });
    events.push({ type: "task_completed", task: i, message: step, delayMs: 900 });
  });
  events.push({ type: "run_completed", message: "Answer ready with citations", delayMs: 400 });
  return events.map((e, id) => ({ ...e, id: id + 1 }));
}

/** Plays events in order like an SSE stream. Returns a cancel function. */
export function playRun(events: RunEvent[], onEvent: (e: RunEvent) => void, startAfterId = 0): () => void {
  let cancelled = false;
  let timer: ReturnType<typeof setTimeout> | undefined;
  const queue = events.filter((e) => e.id > startAfterId);
  const next = () => {
    const e = queue.shift();
    if (!e || cancelled) return;
    timer = setTimeout(() => { if (!cancelled) { onEvent(e); next(); } }, e.delayMs);
  };
  next();
  return () => { cancelled = true; if (timer) clearTimeout(timer); };
}

export type TaskState = "queued" | "running" | "failed" | "retrying" | "completed";
export interface TaskView { title: string; state: TaskState; note?: string }

/** Folds the events applied so far (ids <= lastId) into per-task state — pure, so a resumed run renders identically. */
export function deriveTasks(plan: string[], events: RunEvent[], lastId: number): { tasks: TaskView[]; sources: number; done: boolean } {
  const tasks: TaskView[] = plan.map((title) => ({ title, state: "queued" }));
  let sources = 0;
  let done = false;
  for (const e of events) {
    if (e.id > lastId) break;
    const t = e.task !== undefined ? tasks[e.task] : undefined;
    if (e.type === "task_started" && t) { t.state = "running"; t.note = undefined; }
    if (e.type === "task_failed" && t) { t.state = "failed"; t.note = e.message; }
    if (e.type === "task_retrying" && t) { t.state = "retrying"; t.note = e.message; }
    if (e.type === "task_completed" && t) { t.state = "completed"; t.note = undefined; }
    if (e.type === "source_found") sources += 2;
    if (e.type === "run_completed") done = true;
  }
  return { tasks, sources, done };
}
