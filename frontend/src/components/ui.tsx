"use client";
// Small house components in the shadcn/ui style (Tailwind classes, no runtime theme objects).
import Link from "next/link";
import { useEffect, useRef, type ComponentProps, type ReactNode } from "react";
import { AlertTriangle, CircleSlash, CloudOff, Inbox, Loader2, Lock, Timer, WifiOff } from "lucide-react";
import type { Verdict } from "@/lib/mock-data";

const cx = (...c: (string | false | undefined)[]) => c.filter(Boolean).join(" ");

const btn = {
  primary: "bg-primary text-primary-ink hover:opacity-90",
  secondary: "bg-surface-2 text-ink hover:bg-line",
  ghost: "text-ink hover:bg-surface-2",
  danger: "bg-danger text-white hover:opacity-90",
};
type BtnVariant = keyof typeof btn;
const btnBase = "inline-flex items-center justify-center gap-2 rounded-lg px-3.5 min-h-10 text-sm font-medium transition disabled:opacity-50 disabled:pointer-events-none";

export function Button({ variant = "primary", className, ...p }: ComponentProps<"button"> & { variant?: BtnVariant }) {
  return <button {...p} className={cx(btnBase, btn[variant], className)} />;
}

export function ButtonLink({ variant = "primary", className, ...p }: ComponentProps<typeof Link> & { variant?: BtnVariant }) {
  return <Link {...p} className={cx(btnBase, btn[variant], className)} />;
}

export function Card({ className, ...p }: ComponentProps<"div">) {
  return <div {...p} className={cx("rounded-xl border border-line bg-surface p-5 shadow-[0_1px_2px_rgba(20,24,33,0.06),0_8px_24px_-12px_rgba(20,24,33,0.12)]", className)} />;
}

export function Badge({ className, ...p }: ComponentProps<"span">) {
  return <span {...p} className={cx("inline-flex items-center gap-1 rounded-full border border-line bg-surface-2 px-2 py-0.5 text-xs font-medium text-muted", className)} />;
}

const verdictStyle: Record<Verdict, string> = {
  supported: "text-success border-success/40",
  mixed: "text-warn border-warn/40",
  contradicted: "text-danger border-danger/40",
  insufficient: "text-muted",
};
const verdictLabel: Record<Verdict, string> = {
  supported: "Supported", mixed: "Mixed evidence", contradicted: "Contradicted", insufficient: "Insufficient evidence",
};
export function VerdictBadge({ v }: { v: Verdict }) {
  return <Badge className={verdictStyle[v]}>{verdictLabel[v]}</Badge>;
}

export function PageHeader({ title, sub, actions }: { title: string; sub?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight sm:text-[1.75rem]">{title}</h1>
        {sub && <p className="mt-1 max-w-2xl text-muted">{sub}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}

/** Marks screens whose real backend arrives in a later phase, so sample data is never mistaken for real output. */
export function PreviewNote({ phase, children }: { phase: string; children?: ReactNode }) {
  return (
    <p className="mb-5 rounded-lg border border-dashed border-primary/50 bg-highlight/40 px-3 py-2 text-sm">
      <strong>Development fixture.</strong> Sample data only; the real backend for this screen arrives in {phase}. {children}
    </p>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <span aria-hidden className={cx("block animate-pulse rounded-md bg-surface-2", className)} />;
}

export type UiState = "empty" | "loading" | "error" | "offline" | "denied" | "rate-limited" | "cancelled" | "timeout" | "unsupported";
const states: Record<UiState, { icon: ReactNode; title: string; text: string }> = {
  empty: { icon: <Inbox />, title: "Nothing here yet", text: "Start a research task or upload a document to see it here." },
  loading: { icon: <Loader2 className="animate-spin" />, title: "Loading", text: "Fetching your workspace…" },
  error: { icon: <AlertTriangle />, title: "Something went wrong", text: "The request failed. Your work is saved; try again." },
  offline: { icon: <WifiOff />, title: "You are offline", text: "We will reconnect and resume the progress stream automatically." },
  denied: { icon: <Lock />, title: "Permission denied", text: "You do not have access to this workspace item." },
  "rate-limited": { icon: <Timer />, title: "Rate limit reached", text: "Too many requests. You can retry in about a minute." },
  cancelled: { icon: <CircleSlash />, title: "Research cancelled", text: "Partial findings were kept. You can restart from the plan." },
  timeout: { icon: <Timer />, title: "Timed out", text: "The research budget ran out. Qualified partial findings are shown." },
  unsupported: { icon: <CloudOff />, title: "Not supported on this device", text: "3D views need WebGL. A 2D view is available instead." },
};

export function StateView({ state, action }: { state: UiState; action?: ReactNode }) {
  const s = states[state];
  return (
    <div role={state === "error" ? "alert" : "status"} className="flex flex-col items-center gap-2 rounded-xl border border-dashed border-line px-6 py-10 text-center">
      <div className="text-muted [&_svg]:size-7">{s.icon}</div>
      <p className="font-medium">{s.title}</p>
      <p className="max-w-sm text-sm text-muted">{s.text}</p>
      {action}
    </div>
  );
}

export const STATE_LIST = Object.keys(states) as UiState[];

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  // Hint sits outside the <label> so the accessible name is just the label text.
  return (
    <div className="flex flex-col gap-1.5 text-sm">
      <label className="flex flex-col gap-1.5">
        <span className="font-medium">{label}</span>
        {children}
      </label>
      {hint && <span className="text-xs text-muted">{hint}</span>}
    </div>
  );
}

export const inputCls = "min-h-10 rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted/70";

export { cx };

/** Native <dialog>: built-in focus trap, Escape to close, focus restoration (UI_UX §20 Modal). */
export function Modal({ open, onClose, title, children, actions }: { open: boolean; onClose: () => void; title: string; children: ReactNode; actions?: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog ref={ref} onClose={onClose} aria-labelledby="modal-title"
      className="m-auto w-[min(92vw,30rem)] rounded-xl border border-line bg-elevated p-0 text-ink shadow-2xl backdrop:bg-black/50">
      <div className="p-5">
        <h2 id="modal-title" className="text-lg font-semibold">{title}</h2>
        <div className="mt-2 text-sm text-ink-2">{children}</div>
      </div>
      <div className="flex justify-end gap-2 border-t border-line px-5 py-3">
        <Button variant="secondary" onClick={onClose}>Cancel</Button>
        {actions}
      </div>
    </dialog>
  );
}

/** Tabs with roving focus (arrow keys) per WAI-ARIA tabs pattern. */
export function Tabs<T extends string>({ tabs, value, onChange, label }: { tabs: { id: T; label: string }[]; value: T; onChange: (t: T) => void; label: string }) {
  const onKey = (e: React.KeyboardEvent, i: number) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    const next = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
    onChange(next.id);
    document.getElementById(`tab-${next.id}`)?.focus();
  };
  return (
    <div role="tablist" aria-label={label} className="flex gap-1 overflow-x-auto border-b border-line">
      {tabs.map((t, i) => (
        <button key={t.id} id={`tab-${t.id}`} role="tab" aria-selected={value === t.id} aria-controls={`panel-${t.id}`} tabIndex={value === t.id ? 0 : -1}
          onClick={() => onChange(t.id)} onKeyDown={(e) => onKey(e, i)}
          className={cx("-mb-px min-h-10 whitespace-nowrap border-b-2 px-3 text-sm", value === t.id ? "border-primary font-medium text-primary" : "border-transparent text-muted hover:text-ink")}>
          {t.label}
        </button>
      ))}
    </div>
  );
}

/** Polite, non-blocking status line (UI_UX §20 Toast). */
export function Toast({ message }: { message: string }) {
  return <p role="status" aria-live="polite" className={cx("fixed bottom-4 left-1/2 z-50 -translate-x-1/2 rounded-lg bg-ink px-4 py-2 text-sm text-bg shadow-lg transition", message ? "opacity-100" : "pointer-events-none opacity-0")}>{message}</p>;
}
