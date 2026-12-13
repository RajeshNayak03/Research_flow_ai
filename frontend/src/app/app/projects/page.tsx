"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useHydrated } from "@/lib/use-hydrated";
import { FileText, FolderPlus, ScrollText, Sparkles, Trash2 } from "lucide-react";
import { Button, ButtonLink, Card, Field, Modal, PageHeader, Skeleton, StateView, inputCls } from "@/components/ui";
import { createProject, deleteProject, getProjects } from "@/lib/api";
import type { Project } from "@/lib/mock-data";

function ProjectsInner() {
  const { data, isLoading } = useQuery({ queryKey: ["projects"], queryFn: getProjects });
  const hydrated = useHydrated(); // the server never has the list; match its skeleton on the first client render
  const qc = useQueryClient();
  const refresh = () => qc.invalidateQueries({ queryKey: ["projects"] });
  const add = useMutation({ mutationFn: () => createProject(name.trim(), desc.trim()), onSuccess: () => { refresh(); setName(""); setDesc(""); setCreating(false); } });
  const remove = useMutation({ mutationFn: (id: string) => deleteProject(id), onSuccess: refresh });
  const [creating, setCreating] = useState(useSearchParams().get("new") === "1");
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [q, setQ] = useState("");
  const [confirm, setConfirm] = useState<Project | null>(null);
  const list = (data ?? []).filter((p) => p.name.toLowerCase().includes(q.toLowerCase()));

  const create = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || add.isPending) return;
    add.mutate();
  };

  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Projects" sub="Each project keeps its conversations, documents, plans, notes, citations and reports together."
        actions={<Button onClick={() => setCreating((c) => !c)}><FolderPlus className="size-4" /> New project</Button>} />
      {creating && (
        <Card className="mb-6">
          <form onSubmit={create} className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <div className="flex-1"><Field label="Project name"><input autoFocus required className={inputCls} value={name} onChange={(e) => setName(e.target.value)} /></Field></div>
            <div className="flex-1"><Field label="Description (optional)"><input className={inputCls} value={desc} onChange={(e) => setDesc(e.target.value)} /></Field></div>
            <Button type="submit" disabled={add.isPending}>Create</Button>
          </form>
          {add.error && <p role="alert" className="mt-2 text-sm text-danger">{add.error.message}</p>}
        </Card>
      )}
      <label className="mb-4 flex max-w-sm flex-col gap-1 text-sm"><span className="font-medium">Search projects</span><input className={inputCls} value={q} onChange={(e) => setQ(e.target.value)} /></label>
      {isLoading || !hydrated ? <div className="grid gap-4 md:grid-cols-2"><Skeleton className="h-36" /><Skeleton className="h-36" /></div>
        : list.length === 0 ? <StateView state="empty" />
        : (
          <ul className="grid gap-4 md:grid-cols-2">
            {list.map((p) => (
              <li key={p.id}>
                <Card className="flex h-full flex-col">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h2 className="text-lg font-semibold"><Link href={`/app/projects/${p.id}`} className="hover:text-primary hover:underline">{p.name}</Link></h2>
                      <p className="mt-1 text-sm text-muted">{p.description}</p>
                    </div>
                    <button onClick={() => setConfirm(p)} className="grid size-9 shrink-0 place-items-center rounded-lg text-muted hover:bg-surface-2 hover:text-danger" aria-label={`Delete ${p.name}`}>
                      <Trash2 className="size-4" />
                    </button>
                  </div>
                  <div className="mt-4 flex flex-wrap gap-4 text-sm text-muted">
                    <span className="flex items-center gap-1"><Sparkles className="size-4" />{p.sessions} sessions</span>
                    <Link href={`/app/projects/${p.id}/sources`} className="flex items-center gap-1 hover:text-primary"><FileText className="size-4" />{p.documents} documents</Link>
                    <span className="flex items-center gap-1"><ScrollText className="size-4" />{p.reports} reports</span>
                  </div>
                  <div className="mt-auto flex gap-2 pt-4">
                    <ButtonLink href={`/app/research/new?project=${p.id}`} variant="secondary">New research here</ButtonLink>
                    <ButtonLink href={`/app/projects/${p.id}`} variant="ghost">Open project</ButtonLink>
                  </div>
                  <p className="mt-3 text-xs text-muted">Updated {p.updatedAt}</p>
                </Card>
              </li>
            ))}
          </ul>
        )}
      <Modal open={!!confirm} onClose={() => setConfirm(null)} title={`Delete “${confirm?.name}”?`}
        actions={<Button variant="danger" onClick={() => { remove.mutate(confirm!.id); setConfirm(null); }}>Delete project</Button>}>
        <p>This permanently deletes the project and everything in it: {confirm?.documents} documents with their extracted passages and search index entries, and its saved answers.</p>
      </Modal>
    </div>
  );
}

export default function Projects() {
  return <Suspense><ProjectsInner /></Suspense>;
}
