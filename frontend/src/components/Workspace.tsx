"use client";
import Link from "next/link";
import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Pencil, ThumbsDown, ThumbsUp, Trash2 } from "lucide-react";
import { Button, Card, cx, inputCls } from "@/components/ui";
import {
  addFact, addNote, deleteFact, deleteNote, editFact, editNote, getFacts, getNotes, sendFeedback,
  type FeedbackReason, type Note, type NoteTarget,
} from "@/lib/api";

const REASONS: FeedbackReason[] = ["wrong citation", "missing source", "not relevant", "incorrect", "too long", "other"];

/** Helpful / not helpful on an answer or a report, with optional reasons; a second rating replaces the first. */
export function FeedbackBar({ target }: { target: { target_type: "message" | "run"; target_id: string } }) {
  const [rating, setRating] = useState<1 | -1 | null>(null);
  const [reasons, setReasons] = useState<FeedbackReason[]>([]);
  const [comment, setComment] = useState("");
  const [state, setState] = useState("");
  const send = async (r: 1 | -1, extra = false) => {
    setRating(r);
    if (r === -1 && !extra) return setState(""); // ask why first
    try { await sendFeedback({ ...target, rating: r, reasons, comment }); setState("Thanks, saved."); }
    catch (e) { setState((e as Error).message); }
  };
  return (
    <div className="flex flex-col gap-2 text-sm">
      <div className="flex items-center gap-2">
        <span className="text-muted">Was this useful?</span>
        <button type="button" aria-pressed={rating === 1} onClick={() => send(1)} aria-label="Helpful"
          className={cx("grid size-8 place-items-center rounded-lg hover:bg-surface-2", rating === 1 && "bg-highlight text-primary")}><ThumbsUp className="size-4" /></button>
        <button type="button" aria-pressed={rating === -1} onClick={() => send(-1)} aria-label="Not helpful"
          className={cx("grid size-8 place-items-center rounded-lg hover:bg-surface-2", rating === -1 && "bg-highlight text-primary")}><ThumbsDown className="size-4" /></button>
        {state && <span role="status" className="text-muted">{state}</span>}
      </div>
      {rating === -1 && !state && (
        <div className="flex flex-col gap-2 rounded-lg bg-surface-2 p-3">
          <fieldset className="flex flex-wrap gap-2"><legend className="sr-only">What was wrong?</legend>
            {REASONS.map((r) => (
              <label key={r} className="flex items-center gap-1.5 rounded-full border border-line bg-surface px-2.5 py-1">
                <input type="checkbox" checked={reasons.includes(r)} onChange={(e) => setReasons((x) => e.target.checked ? [...x, r] : x.filter((y) => y !== r))} />{r}
              </label>
            ))}
          </fieldset>
          <label className="sr-only" htmlFor={`fb-${target.target_id}`}>Comment</label>
          <input id={`fb-${target.target_id}`} className={inputCls} placeholder="Anything else? (optional)" value={comment} onChange={(e) => setComment(e.target.value)} />
          <div><Button variant="secondary" onClick={() => send(-1, true)}>Send</Button></div>
        </div>
      )}
    </div>
  );
}

/** Save a cited passage (or a run, or a document) to the project's bookmarks. */
export function BookmarkButton({ projectId, target, label = "Bookmark" }: { projectId: string; target: NoteTarget; label?: string }) {
  const qc = useQueryClient();
  const [done, setDone] = useState(false);
  return (
    <button type="button" disabled={done} className="inline-flex items-center gap-1 text-sm text-primary underline disabled:text-muted disabled:no-underline"
      onClick={async () => { await addNote(projectId, { kind: "bookmark", target }); setDone(true); qc.invalidateQueries({ queryKey: ["notes", projectId] }); }}>
      <Bookmark className="size-3.5" /> {done ? "Bookmarked" : label}
    </button>
  );
}

function targetLink(projectId: string, t: NoteTarget) {
  if (t.type === "run") return { href: `/app/projects/${projectId}/research/${t.run_id}`, text: t.question ?? "Research run" };
  const q = t.type === "passage" ? `?page=${t.page}${t.char_start != null ? `&start=${t.char_start}&end=${t.char_end}` : ""}` : "";
  return { href: `/app/projects/${projectId}/sources/${t.document_id}${q}`, text: `${t.filename ?? "Source"}${t.type === "passage" ? `, page ${t.page}` : ""}` };
}

function EditableRow({ text, onSave, onDelete, children }: { text: string; onSave: (t: string) => Promise<unknown>; onDelete: () => Promise<unknown>; children?: React.ReactNode }) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(text);
  return (
    <li className="flex items-start gap-2 px-4 py-2 text-sm">
      <div className="min-w-0 flex-1">
        {children}
        {editing ? (
          <form className="flex gap-2" onSubmit={async (e) => { e.preventDefault(); await onSave(draft); setEditing(false); }}>
            <label className="sr-only" htmlFor="edit-row">Edit</label>
            <input id="edit-row" className={cx(inputCls, "flex-1")} value={draft} onChange={(e) => setDraft(e.target.value)} autoFocus />
            <Button type="submit" variant="secondary">Save</Button>
          </form>
        ) : text && <p className="whitespace-pre-wrap">{text}</p>}
      </div>
      {!editing && <button onClick={() => { setDraft(text); setEditing(true); }} className="grid size-8 shrink-0 place-items-center rounded-lg text-muted hover:bg-surface-2" aria-label="Edit"><Pencil className="size-4" /></button>}
      <button onClick={onDelete} className="grid size-8 shrink-0 place-items-center rounded-lg text-muted hover:bg-surface-2" aria-label="Delete"><Trash2 className="size-4" /></button>
    </li>
  );
}

/** Long-term memory: facts the user asked to remember, used to read follow-up questions, never as evidence. */
export function FactsCard({ projectId }: { projectId: string }) {
  const qc = useQueryClient();
  const facts = useQuery({ queryKey: ["facts", projectId], queryFn: () => getFacts(projectId) });
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const refresh = () => qc.invalidateQueries({ queryKey: ["facts", projectId] });
  const add = async (e: React.FormEvent) => {
    e.preventDefault(); setError("");
    try { await addFact(projectId, draft); setDraft(""); refresh(); } catch (err) { setError((err as Error).message); }
  };
  return (
    <Card className="mb-6 p-0">
      <h2 className="border-b border-line px-4 py-3 font-semibold">Remembered facts</h2>
      <p className="px-4 pt-3 text-xs text-muted">Things to keep in mind for every question in this project, such as your topic or scope. They help read questions like &ldquo;studies on my topic&rdquo; and are never cited as evidence.</p>
      <ul className="divide-y divide-line">
        {facts.data?.items.map((f) => <EditableRow key={f.id} text={f.text} onSave={(t) => editFact(f.id, t).then(refresh)} onDelete={() => deleteFact(f.id).then(refresh)} />)}
      </ul>
      <form onSubmit={add} className="flex gap-2 p-4">
        <label className="sr-only" htmlFor="fact-in">Remember</label>
        <input id="fact-in" className={cx(inputCls, "flex-1")} placeholder="e.g. My thesis is on school meal programmes in India" value={draft} onChange={(e) => setDraft(e.target.value)} />
        <Button type="submit" variant="secondary" disabled={draft.trim().length < 2}>Remember</Button>
      </form>
      {error && <p role="alert" className="px-4 pb-3 text-sm text-danger">{error}</p>}
    </Card>
  );
}

/** The project's notes and bookmarks. */
export function NotesCard({ projectId }: { projectId: string }) {
  const qc = useQueryClient();
  const notes = useQuery({ queryKey: ["notes", projectId], queryFn: () => getNotes(projectId) });
  const [draft, setDraft] = useState("");
  const refresh = () => qc.invalidateQueries({ queryKey: ["notes", projectId] });
  const row = (n: Note) => {
    const link = n.target && targetLink(projectId, n.target);
    return (
      <EditableRow key={n.id} text={n.text} onSave={(t) => editNote(n.id, t).then(refresh)} onDelete={() => deleteNote(n.id).then(refresh)}>
        {link && <p className="flex items-center gap-1"><Bookmark className="size-3.5 shrink-0 text-primary" /><Link href={link.href} className="truncate text-primary underline">{link.text}</Link></p>}
        {n.target?.type === "passage" && n.target.text && <p className="line-clamp-2 text-xs text-muted">&ldquo;{n.target.text}&rdquo;</p>}
      </EditableRow>
    );
  };
  return (
    <Card className="mb-6 p-0">
      <h2 className="border-b border-line px-4 py-3 font-semibold">Notes and bookmarks</h2>
      {(notes.data?.length ?? 0) === 0 && <p className="px-4 pt-3 text-sm text-muted">No notes yet. Bookmark a cited passage from an answer, or write a note here.</p>}
      <ul className="divide-y divide-line">{notes.data?.map(row)}</ul>
      <form onSubmit={async (e) => { e.preventDefault(); await addNote(projectId, { text: draft }); setDraft(""); refresh(); }} className="flex gap-2 p-4">
        <label className="sr-only" htmlFor="note-in">New note</label>
        <input id="note-in" className={cx(inputCls, "flex-1")} placeholder="Write a note" value={draft} onChange={(e) => setDraft(e.target.value)} />
        <Button type="submit" variant="secondary" disabled={!draft.trim()}>Add</Button>
      </form>
    </Card>
  );
}
