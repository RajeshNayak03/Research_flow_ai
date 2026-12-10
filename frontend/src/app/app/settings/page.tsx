"use client";
import { useState } from "react";
import { Download, Trash2 } from "lucide-react";
import { Button, Card, Field, Modal, PageHeader, Toast, cx, inputCls } from "@/components/ui";
import { STYLES, download } from "@/lib/citations";
import { MODES } from "@/lib/modes";
import { useApp, type TextSize, type Theme } from "@/lib/store";
import { useHydrated } from "@/lib/use-hydrated";
import { useToast } from "@/lib/use-toast";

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
  const [confirm, setConfirm] = useState(false);
  const [toast, show] = useToast();
  const [defaults, setDefaults] = useState({ mode: "quick", style: "APA", language: "English" });
  if (!hydrated) return null;

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-6">
      <PageHeader title="Settings" />
      <Card className="grid gap-4">
        <h2 className="font-semibold">Profile</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Display name"><input className={inputCls} defaultValue="Researcher" /></Field>
          <Field label="Email" hint="Managed by sign-in (Phase 2)."><input className={inputCls} disabled placeholder="you@example.com" /></Field>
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
      </Card>

      <Card className="grid gap-4">
        <h2 className="font-semibold">Research defaults</h2>
        <div className="grid gap-4 sm:grid-cols-3">
          <Field label="Default mode"><select className={inputCls} value={defaults.mode} onChange={(e) => setDefaults({ ...defaults, mode: e.target.value })}>{MODES.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}</select></Field>
          <Field label="Citation style"><select className={inputCls} value={defaults.style} onChange={(e) => setDefaults({ ...defaults, style: e.target.value })}>{STYLES.map((s) => <option key={s}>{s}</option>)}</select></Field>
          <Field label="Output language"><select className={inputCls} value={defaults.language} onChange={(e) => setDefaults({ ...defaults, language: e.target.value })}>{["English", "Hindi", "Telugu", "Spanish"].map((s) => <option key={s}>{s}</option>)}</select></Field>
        </div>
        <p className="text-xs text-muted">Defaults are not persisted until the backend exists.</p>
      </Card>

      <Card className="grid gap-2">
        <h2 className="font-semibold">AI provider</h2>
        <p className="text-sm text-ink-2">No provider is connected in this preview, so no data leaves your browser.</p>
        <p className="text-sm text-muted">Planned (pending approval): a provider-independent gateway with a local model by default. When a hosted provider is used, this page will name it before any document is sent.</p>
      </Card>

      <Card className="grid gap-3">
        <h2 className="font-semibold">Privacy and data</h2>
        <p className="text-sm text-ink-2">This preview stores your research runs, report drafts and preferences only in this browser.</p>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={() => { download("researchflow-data.json", localStorage.getItem("researchflow-ui") ?? "{}", "application/json"); show("Data exported"); }}><Download className="size-4" /> Export my data</Button>
          <Button variant="danger" onClick={() => setConfirm(true)}><Trash2 className="size-4" /> Delete local data</Button>
        </div>
      </Card>

      <Modal open={confirm} onClose={() => setConfirm(false)} title="Delete all local data?"
        actions={<Button variant="danger" onClick={() => { Object.keys(localStorage).filter((k) => k.startsWith("researchflow") || k.startsWith("notes:")).forEach((k) => localStorage.removeItem(k)); location.href = "/"; }}>Delete everything</Button>}>
        <p>This removes your research runs, report drafts, notes and preferences from this browser. It cannot be undone.</p>
      </Modal>
      <Toast message={toast} />
    </div>
  );
}
