"use client";
import { useState } from "react";
import { Download, Trash2 } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { Button, Card, Field, Modal, PageHeader, cx, inputCls } from "@/components/ui";
import { deleteAccount, getMe, getUsage } from "@/lib/api";
import { useApp, type TextSize, type Theme } from "@/lib/store";
import { useHydrated } from "@/lib/use-hydrated";

function Segmented<T extends string>({ label, value, options, onChange }: { label: string; value: T; options: [T, string][]; onChange: (v: T) => void }) {
  return (
    <fieldset>
      <legend className="mb-1.5 text-sm font-medium">{label}</legend>
      <div className="inline-flex rounded-lg border border-line bg-surface-2 p-1">
        {options.map(([v, l]) => (
          <label key={v} className={cx("flex min-h-9 cursor-pointer items-center rounded-md px-3 text-sm has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-[var(--accent)]", value === v ? "bg-surface font-medium shadow-sm" : "text-muted")}>
            <input type="radio" className="sr-only" name={label} checked={value === v} onChange={() => onChange(v)} />{l}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

export default function Settings() {
  const hydrated = useHydrated();
  const app = useApp();
  const me = useQuery({ queryKey: ["me"], queryFn: getMe });
  const usage = useQuery({ queryKey: ["usage"], queryFn: getUsage });
  const [confirm, setConfirm] = useState(false);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (!hydrated) return null;

  const remove = async () => {
    setBusy(true); setError("");
    try {
      await deleteAccount(password);
      Object.keys(localStorage).filter((k) => k.startsWith("researchflow") || k.startsWith("notes:")).forEach((k) => localStorage.removeItem(k));
      location.href = "/";
    } catch (e) { setError((e as Error).message); setBusy(false); }
  };

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-6">
      <PageHeader title="Settings" />
      <Card className="grid gap-4">
        <h2 className="font-semibold">Profile</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Display name"><input className={inputCls} disabled value={me.data?.name || "—"} /></Field>
          <Field label="Email"><input className={inputCls} disabled value={me.data?.email ?? ""} /></Field>
        </div>
      </Card>

      <Card className="grid gap-5">
        <h2 className="font-semibold">Appearance and accessibility</h2>
        <Segmented<Theme> label="Theme" value={app.theme} onChange={(theme) => app.set({ theme })} options={[["light", "Light"], ["dark", "Dark"], ["system", "System"]]} />
        <Segmented<TextSize> label="Text size" value={app.textSize} onChange={(textSize) => app.set({ textSize })} options={[["sm", "Small"], ["md", "Default"], ["lg", "Large"]]} />
        <label className="flex min-h-10 items-center gap-3 text-sm">
          <input type="checkbox" className="size-4 accent-[var(--primary)]" checked={app.reduceMotion} onChange={(e) => app.set({ reduceMotion: e.target.checked })} />
          Reduce motion (turns off the 3D hero, parallax and non-essential transitions)
        </label>
        <p className="text-xs text-muted">These are saved in this browser.</p>
      </Card>

      <Card className="grid gap-2">
        <h2 className="font-semibold">AI models</h2>
        <p className="text-sm text-ink-2">
          Questions without documents go to {usage.data?.gemini.configured ? <>Gemini ({usage.data.gemini.model})</> : "Gemini, once an API key is set on the server"}, with the
          local model{usage.data ? <> ({usage.data.local.model})</> : null} as the fallback. Text from your documents goes only to the local model,
          unless you allow cloud AI in that project&apos;s settings. Embeddings ({usage.data?.local.embed_model ?? "local"}) always run on the server.
        </p>
      </Card>

      <Card className="grid gap-3">
        <h2 className="font-semibold">Privacy and data</h2>
        <p className="text-sm text-ink-2">Your projects, sources, chats, research runs and datasets are stored on the ResearchFlow server. The export is a JSON file of all of it, without the uploaded files themselves.</p>
        <div className="flex flex-wrap gap-2">
          <a href="/api/v1/me/export" download className="inline-flex min-h-10 items-center gap-2 rounded-lg bg-surface-2 px-4 text-sm font-medium hover:bg-line"><Download className="size-4" /> Export my data</a>
          <Button variant="danger" onClick={() => setConfirm(true)}><Trash2 className="size-4" /> Delete my account</Button>
        </div>
      </Card>

      <Modal open={confirm} onClose={() => setConfirm(false)} title="Delete your account?"
        actions={<Button variant="danger" disabled={!password || busy} onClick={remove}>Delete everything</Button>}>
        <p>This deletes your account, every project, uploaded file, search index, chat, research run and dataset. It cannot be undone.</p>
        <Field label="Your password"><input type="password" className={inputCls} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" /></Field>
        {error && <p role="alert" className="text-sm text-danger">{error}</p>}
      </Modal>
    </div>
  );
}
