"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";
import {
  BarChart3, FlaskConical, BookMarked, ChevronRight, FileText, FolderKanban, Gauge, Home, LibraryBig, LogOut, Menu, Moon, Network,
  PanelLeftClose, PanelLeftOpen, Plus, ScrollText, Search, Settings, Sun, User, X,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { getProjects, logout } from "@/lib/api";
import { cx } from "@/components/ui";
import { useApp } from "@/lib/store";
import { useHydrated } from "@/lib/use-hydrated";

// Navigation per UI_UX §6.
const NAV: { group: string; items: { href: string; label: string; icon: ReactNode }[] }[] = [
  { group: "Workspace", items: [
    { href: "/app", label: "Dashboard", icon: <Home /> },
    { href: "/app/research/new", label: "New research", icon: <Plus /> },
    { href: "/app/projects", label: "Projects", icon: <FolderKanban /> },
    { href: "/app/library", label: "Library", icon: <FileText /> },
    { href: "/app/reports", label: "Reports", icon: <ScrollText /> },
    { href: "/app/literature", label: "Literature review", icon: <LibraryBig /> },
    { href: "/app/citations", label: "Citation manager", icon: <BookMarked /> },
  ] },
  { group: "Analysis", items: [
    { href: "/app/graph", label: "Knowledge graph", icon: <Network /> },
    { href: "/app/data", label: "Data analysis", icon: <BarChart3 /> },
    { href: "/app/evaluation", label: "Evaluation", icon: <FlaskConical /> },
  ] },
  { group: "Account", items: [
    { href: "/app/usage", label: "Usage", icon: <Gauge /> },
    { href: "/app/settings", label: "Settings", icon: <Settings /> },
  ] },
];

const LABELS: Record<string, string> = {
  app: "Dashboard", research: "Research", new: "New research", projects: "Projects", library: "Library", reports: "Reports",
  sources: "Sources", literature: "Literature review", citations: "Citation manager", graph: "Knowledge graph", data: "Data analysis",
  usage: "Usage", settings: "Settings", evaluation: "Evaluation",
};

function Breadcrumbs({ path }: { path: string }) {
  const parts = path.split("/").filter(Boolean);
  const { data: projects } = useQuery({ queryKey: ["projects"], queryFn: getProjects, enabled: parts.includes("projects") });
  const crumbs = parts.map((p, i) => ({
    // "research" and project-level "reports" are path segments, not pages, so they are not links.
    href: p === "research" || (p === "reports" && parts.includes("projects")) ? "" : "/" + parts.slice(0, i + 1).join("/"),
    label: LABELS[p] ?? projects?.find((x) => x.id === p)?.name 
      ?? (p.startsWith("s-") || parts[i - 1] === "research" ? "Run" : parts[i - 1] === "reports" ? "Report" : parts[i - 1] === "sources" ? "Document" : p),
  })).filter((c) => !(c.label === "Research" && parts.includes("projects")));
  return (
    <nav aria-label="Breadcrumb" className="hidden min-w-0 lg:block">
      <ol className="flex items-center gap-1 text-sm text-muted">
        {crumbs.map((c, i) => (
          <li key={i} className="flex min-w-0 items-center gap-1">
            {i > 0 && <ChevronRight className="size-3.5 shrink-0" />}
            {i === crumbs.length - 1 || !c.href ? <span aria-current={i === crumbs.length - 1 ? "page" : undefined} className={i === crumbs.length - 1 ? "max-w-56 truncate text-ink" : "max-w-40 truncate"}>{c.label}</span>
              : <Link href={c.href} className="max-w-40 truncate hover:text-ink">{c.label}</Link>}
          </li>
        ))}
      </ol>
    </nav>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const { sidebarCollapsed, theme, set } = useApp();
  const hydrated = useHydrated(); // persisted prefs exist only on the client; avoid hydration mismatches
  const collapsed = hydrated && sidebarCollapsed;
  const [mobileOpen, setMobileOpen] = useState(false);
  const isActive = (href: string) => (href === "/app" ? path === "/app" : path.startsWith(href));
  const dark = hydrated && (theme === "dark" || (theme === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches));

  const nav = (compact: boolean) => (
    <nav aria-label="Workspace" className="flex flex-1 flex-col gap-5 overflow-y-auto px-3 py-4">
      {NAV.map((g) => (
        <div key={g.group}>
          {!compact && <p className="mb-1 px-2 text-[11px] font-semibold uppercase tracking-wider text-muted">{g.group}</p>}
          <ul className="flex flex-col gap-0.5">
            {g.items.map((it) => (
              <li key={it.href}>
                <Link
                  href={it.href}
                  onClick={() => setMobileOpen(false)}
                  title={compact ? it.label : undefined}
                  aria-current={isActive(it.href) ? "page" : undefined}
                  className={cx(
                    "flex min-h-10 items-center gap-3 rounded-lg px-2.5 text-sm [&_svg]:size-[18px]",
                    isActive(it.href) ? "bg-primary/12 font-medium text-primary" : "text-ink hover:bg-surface-2",
                    compact && "justify-center",
                  )}
                >
                  {it.icon}{!compact && it.label}
                  {compact && <span className="sr-only">{it.label}</span>}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </nav>
  );

  const brand = (compact: boolean) => (
    <Link href="/app" className="flex h-14 items-center gap-2 border-b border-line px-4 font-display text-lg">
      <span className="grid size-7 shrink-0 place-items-center rounded-md bg-primary text-sm text-primary-ink">R</span>
      {!compact && "ResearchFlow"}
    </Link>
  );

  return (
    <div className="flex min-h-dvh">
      {/* Desktop sidebar */}
      <aside className={cx("sticky top-0 hidden h-dvh shrink-0 flex-col border-r border-line bg-surface md:flex", collapsed ? "w-16" : "w-60")}>
        {brand(collapsed)}
        {nav(collapsed)}
        <button
          onClick={() => set({ sidebarCollapsed: !collapsed })}
          className="m-3 flex min-h-10 items-center justify-center gap-2 rounded-lg text-sm text-muted hover:bg-surface-2"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <PanelLeftOpen className="size-4" /> : <><PanelLeftClose className="size-4" /> Collapse</>}
        </button>
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 md:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <div className="absolute inset-0 bg-black/40" onClick={() => setMobileOpen(false)} />
          <aside className="absolute inset-y-0 left-0 flex w-72 flex-col bg-surface">
            <div className="flex items-center justify-between pr-2">{brand(false)}
              <button onClick={() => setMobileOpen(false)} className="grid size-10 place-items-center rounded-lg hover:bg-surface-2" aria-label="Close navigation"><X className="size-5" /></button>
            </div>
            {nav(false)}
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center gap-2 border-b border-line bg-bg/85 px-3 backdrop-blur md:px-6">
          <button onClick={() => setMobileOpen(true)} className="grid size-10 place-items-center rounded-lg hover:bg-surface-2 md:hidden" aria-label="Open navigation">
            <Menu className="size-5" />
          </button>
          <Breadcrumbs path={path} />
          <form role="search" className="relative ml-auto w-full max-w-xs" onSubmit={(e) => { e.preventDefault(); router.push(`/app/library?q=${encodeURIComponent(new FormData(e.currentTarget).get("q") as string)}`); }}>
            <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" />
            <input name="q" aria-label="Search sources in the library" placeholder="Search library…" className="h-10 w-full rounded-lg border border-line bg-surface pl-9 pr-3 text-sm" />
          </form>
          <div className="flex items-center gap-1">
            <button
              onClick={() => set({ theme: dark ? "light" : "dark" })}
              className="grid size-10 place-items-center rounded-lg hover:bg-surface-2"
              aria-label={dark ? "Switch to light theme" : "Switch to dark theme"}
            >
              {dark ? <Sun className="size-[18px]" /> : <Moon className="size-[18px]" />}
            </button>
            <button
              onClick={() => { logout().finally(() => { set({ signedIn: false }); router.push("/"); }); }}
              className="flex h-10 items-center gap-2 rounded-lg px-2 text-sm hover:bg-surface-2"
              aria-label="Sign out"
            >
              <span className="grid size-7 place-items-center rounded-full bg-accent text-white"><User className="size-4" /></span>
              <LogOut className="size-4 text-muted" />
            </button>
          </div>
        </header>
        <main id="main" className="min-w-0 flex-1 px-4 py-6 md:px-8">{children}</main>
      </div>
    </div>
  );
}
