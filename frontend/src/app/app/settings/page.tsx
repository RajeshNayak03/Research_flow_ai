"use client";
import { useState } from "react";
import { Download, Trash2 } from "lucide-react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Button, Card, Field, Modal, PageHeader, cx, inputCls } from "@/components/ui";
import { deleteAccount, getAudit, getMe, getUsage, mfaDisable, mfaEnable, mfaSetup, resendVerification } from "@/lib/api";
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

const ACTIONS: Record<string, string> = {
  "account.created": "Account created", login: "Signed in", "login.failed": "Failed sign-in", logout: "Signed out",
  "email.verified": "Email confirmed", "password.reset_requested": "Password reset requested", "password.reset": "Password reset",
  "mfa.enabled": "Two-factor sign-in turned on", "mfa.disabled": "Two-factor sign-in turned off",
  "project.deleted": "Project deleted", "document.deleted": "Source deleted", "dataset.deleted": "Dataset deleted",
  "account.exported": "Data exported", "privacy.cloud_allowed": "Cloud AI allowed for a project", "privacy.cloud_blocked": "Cloud AI turned off for a project",
};

function Security() {
  const qc = useQueryClient();
  const me = useQuery({ queryKey: ["me"], queryFn: getMe });
  const audit = useQuery({ queryKey: ["audit"], queryFn: getAudit });
  const [setup, setSetup] = useState<{ secret: string; otpauth_uri: string } | null>(null);
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [msg, setMsg] = useState("");
  const run = async (fn: () => Promise<unknown>, ok: string) => {
    setMsg("");
    try { await fn(); setMsg(ok); setCode(""); setPassword(""); qc.invalidateQueries({ queryKey: ["me"] }); qc.invalidateQueries({ queryKey: ["audit"] }); }
    catch (e) { setMsg((e as Error).message); }
  };
  if (!me.data) return null;
  const on = me.data.mfa_enabled;
  return (
    <Card className="grid gap-4">
      <h2 className="font-semibold">Security</h2>
      <p className="text-sm">Email: {me.data.email_verified ? "confirmed" : <>not confirmed yet. <button type="button" className="text-primary underline"
        onClick={() => run(resendVerification, "A new confirmation link was sent.")}>Send the link again</button></>}</p>
      <div className="grid gap-2">
        <p className="text-sm font-medium">Two-factor sign-in: {on ? "on" : "off"}</p>
        {!on && !setup && <div><Button variant="secondary" onClick={() => run(async () => setSetup(await mfaSetup()), "")}>Set up an authenticator app</Button></div>}
        {!on && setup && (
          <div className="grid gap-2 rounded-lg bg-surface-2 p-3 text-sm">
            <p>Add this key to an authenticator app (Google Authenticator, Microsoft Authenticator, Aegis, 1Password), then enter the code it shows.</p>
            <code className="select-all break-all rounded bg-surface p-2 font-mono">{setup.secret.match(/.{1,4}/g)?.join(" ")}</code>
            <a className="text-primary underline" href={setup.otpauth_uri}>Open in an authenticator app on this device</a>
            <div className="flex gap-2">
              <label className="sr-only" htmlFor="mfa-code">Code</label>
              <input id="mfa-code" className={cx(inputCls, "w-40")} inputMode="numeric" autoComplete="one-time-code" value={code} onChange={(e) => setCode(e.target.value)} placeholder="123456" />
              <Button disabled={code.length < 6} onClick={() => run(async () => { await mfaEnable(code); setSetup(null); }, "Two-factor sign-in is on.")}>Turn on</Button>
            </div>
          </div>
        )}
        {on && (
          <div className="flex flex-wrap items-end gap-2">
            <Field label="Password"><input type="password" className={inputCls} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" /></Field>
            <Field label="Current code"><input className={cx(inputCls, "w-32")} inputMode="numeric" value={code} onChange={(e) => setCode(e.target.value)} /></Field>
            <Button variant="secondary" disabled={!password || code.length < 6} onClick={() => run(() => mfaDisable(password, code), "Two-factor sign-in is off.")}>Turn off</Button>
          </div>
        )}
      </div>
      {msg && <p role="status" className="text-sm">{msg}</p>}
      <div>
        <p className="mb-1 text-sm font-medium">Recent account activity</p>
        <ul className="divide-y divide-line text-sm">
          {(audit.data ?? []).slice(0, 10).map((e, i) => (
            <li key={i} className="flex justify-between gap-3 py-1.5">
              <span>{ACTIONS[e.action] ?? e.action}{e.detail?.project ? `: ${e.detail.project}` : e.detail?.document ? `: ${e.detail.document}` : e.detail?.dataset ? `: ${e.detail.dataset}` : ""}</span>
              <span className="shrink-0 text-muted">{new Date(e.at).toLocaleString()}{e.ip ? ` · ${e.ip}` : ""}</span>
            </li>
          ))}
        </ul>
      </div>
    </Card>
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
          unless you allow cloud AI in that project&apos;s settings; then emails, phone numbers, card and ID numbers are masked before the text leaves. Embeddings ({usage.data?.local.embed_model ?? "local"}) always run on the server.
        </p>
      </Card>

      <Security />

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
