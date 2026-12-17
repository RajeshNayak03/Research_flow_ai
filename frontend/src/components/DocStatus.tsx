import { CheckCircle2, CircleDashed, History, Loader2, Lock, ShieldCheck, Upload, XCircle } from "lucide-react";
import type { DocStatus as S } from "@/lib/mock-data";

// Text + icon, never colour alone (UI_UX §4).
const map: Record<S, { label: string; cls: string; icon: React.ReactNode }> = {
  uploaded: { label: "Uploaded", cls: "text-muted", icon: <Upload className="size-3.5" /> },
  validating: { label: "Validating", cls: "text-warn", icon: <ShieldCheck className="size-3.5" /> },
  parsing: { label: "Parsing", cls: "text-warn", icon: <CircleDashed className="size-3.5" /> },
  indexing: { label: "Indexing", cls: "text-warn", icon: <Loader2 className="size-3.5 animate-spin" /> },
  ready: { label: "Ready", cls: "text-success", icon: <CheckCircle2 className="size-3.5" /> },
  failed: { label: "Failed", cls: "text-danger", icon: <XCircle className="size-3.5" /> },
  restricted: { label: "Restricted", cls: "text-ink-2", icon: <Lock className="size-3.5" /> },
  superseded: { label: "Older version", cls: "text-muted", icon: <History className="size-3.5" /> },
};

export function DocStatus({ status }: { status: S }) {
  const m = map[status];
  return <span className={`inline-flex items-center gap-1 text-xs font-medium ${m.cls}`}>{m.icon}{m.label}</span>;
}
