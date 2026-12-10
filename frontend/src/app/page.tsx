"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, BookOpenCheck, FileSearch, ListChecks, Lock, Pause, Play, ScrollText, Search, ShieldCheck, Workflow } from "lucide-react";
import { ButtonLink, Card, VerdictBadge } from "@/components/ui";
import { useApp } from "@/lib/store";

const Hero3D = dynamic(() => import("@/components/Hero3D"), { ssr: false });

function hasWebGL() {
  try { return !!document.createElement("canvas").getContext("webgl2"); } catch { return false; }
}

/** Static poster: the LCP element and the fallback when 3D is off. */
function Poster() {
  return (
    <svg viewBox="0 0 400 300" className="absolute inset-0 h-full w-full" aria-hidden>
      {[[60, 60], [300, 40], [330, 200], [40, 210], [180, 250]].map(([x, y], i) => (
        <rect key={i} x={x} y={y} width="46" height="60" rx="3" fill="var(--surface)" stroke="var(--line)" transform={`rotate(${i * 9 - 18} ${x} ${y})`} />
      ))}
      {[[200, 150, 230, 120], [200, 150, 165, 115], [200, 150, 215, 190], [200, 150, 170, 180], [230, 120, 250, 160]].map(([a, b, c, d], i) => (
        <line key={i} x1={a} y1={b} x2={c} y2={d} stroke="var(--primary)" strokeWidth="1.5" opacity="0.7" />
      ))}
      {[[230, 120], [165, 115], [215, 190], [170, 180], [250, 160]].map(([x, y], i) => <circle key={i} cx={x} cy={y} r="6" fill="var(--primary)" />)}
      <circle cx="200" cy="150" r="11" fill="var(--link)" />
    </svg>
  );
}

const steps = [
  { icon: <ListChecks />, t: "Ask and plan", d: "Describe your objective. For deeper work you review and edit a research plan before anything runs." },
  { icon: <ShieldCheck />, t: "Discover and verify", d: "Papers, the web and your own files are searched together. Each material claim is checked against its original passage." },
  { icon: <ScrollText />, t: "Read, inspect, export", d: "A structured, cited answer where every number opens the exact passage, ready to edit into a report." },
];

const capabilities = [
  { icon: <Search />, t: "Hybrid retrieval", d: "Keyword and meaning-based search combined, then re-ranked, so exact terms and paraphrases are both found." },
  { icon: <Workflow />, t: "Research agents", d: "Multi-step investigations with visible tasks, budgets and a cancel button — never a black box." },
  { icon: <BookOpenCheck />, t: "Evidence verification", d: "Claims are labelled supported, mixed, contradicted or insufficient, with the passage that decides it." },
  { icon: <FileSearch />, t: "Document intelligence", d: "PDFs, Word files, slides and datasets parsed with page references preserved." },
];

const faq = [
  ["Does it guarantee correct answers?", "No. It shows where every claim comes from and flags weak or conflicting evidence so you can judge for yourself."],
  ["Which sources does it use?", "Your uploaded documents, open academic indexes and the web, filtered by the scope you choose for each task."],
  ["Is this a working product?", "This is a portfolio project in development. The interface you see uses clearly labelled sample data until the backend is built."],
] as const;

export default function Landing() {
  const reduceMotion = useApp((s) => s.reduceMotion);
  const [show3D, setShow3D] = useState(false);
  const [paused, setPaused] = useState(false);
  useEffect(() => {
    const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const desktop = window.matchMedia("(min-width: 1024px)").matches; // static poster on mobile/tablet (UI_UX §26.3)
    if (!reduceMotion && !prefersReduced && desktop && hasWebGL()) {
      const id = window.setTimeout(() => setShow3D(true), 300); // hydrate WebGL after first paint
      return () => window.clearTimeout(id);
    }
    setShow3D(false);
  }, [reduceMotion]);

  return (
    <div>
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <Link href="/" className="flex items-center gap-2 font-display text-xl">
          <span className="grid size-8 place-items-center rounded-lg bg-primary text-primary-ink">R</span> ResearchFlow
        </Link>
        <nav className="flex items-center gap-1 text-sm" aria-label="Main">
          <a href="#how" className="hidden rounded-md px-3 py-2 hover:bg-surface-2 sm:block">How it works</a>
          <a href="#capabilities" className="hidden rounded-md px-3 py-2 hover:bg-surface-2 sm:block">Capabilities</a>
          <a href="#privacy" className="hidden rounded-md px-3 py-2 hover:bg-surface-2 sm:block">Privacy</a>
          <Link href="/login" className="rounded-md px-3 py-2 hover:bg-surface-2">Sign in</Link>
          <ButtonLink href="/signup">Start research</ButtonLink>
        </nav>
      </header>

      <main id="main">
        <section className="mx-auto grid max-w-6xl items-center gap-10 px-6 pb-16 pt-8 lg:grid-cols-[1.05fr_1fr]">
          <div>
            <p className="mb-4 text-sm font-medium uppercase tracking-[0.18em] text-link">Evidence-grounded research</p>
            <h1 className="font-display text-5xl leading-[1.05] tracking-tight sm:text-6xl">Research deeper. Verify every claim.</h1>
            <p className="mt-5 max-w-xl text-lg text-muted">
              ResearchFlow plans your research, reads papers, the web and your own documents, checks every claim against its source,
              and gives you a report where each sentence leads back to the passage it came from.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <ButtonLink href="/signup" className="min-h-11 px-5">Start research <ArrowRight className="size-4" /></ButtonLink>
              <ButtonLink href="#how" variant="secondary" className="min-h-11 px-5">See how it works</ButtonLink>
            </div>
          </div>
          <div className="relative aspect-[4/3] overflow-hidden rounded-2xl border border-line bg-surface-2">
            <Poster />
            {show3D && <Hero3D paused={paused} onFail={() => setShow3D(false)} />}
            {show3D && (
              <button onClick={() => setPaused((p) => !p)} className="absolute bottom-3 right-3 grid size-10 place-items-center rounded-lg border border-line bg-surface/90 text-ink hover:bg-surface"
                aria-label={paused ? "Play background animation" : "Pause background animation"}>
                {paused ? <Play className="size-4" /> : <Pause className="size-4" />}
              </button>
            )}
          </div>
        </section>

        <section id="how" className="border-y border-line bg-surface">
          <div className="mx-auto max-w-6xl px-6 py-16">
            <h2 className="font-display text-3xl">From question to cited answer in three steps</h2>
            <ol className="mt-8 grid gap-8 md:grid-cols-3">
              {steps.map((s, i) => (
                <li key={s.t} className="relative">
                  <div className="flex items-center gap-3 text-primary [&_svg]:size-5">
                    {s.icon}<span className="text-sm font-semibold tracking-wide text-muted">0{i + 1}</span>
                  </div>
                  <h3 className="mt-3 text-lg font-semibold">{s.t}</h3>
                  <p className="mt-1 text-sm text-muted">{s.d}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section id="capabilities" className="mx-auto grid max-w-6xl gap-10 px-6 py-16 lg:grid-cols-[1fr_1.1fr]">
          <div>
            <h2 className="font-display text-3xl">Every sentence, traceable.</h2>
            <ul className="mt-6 space-y-5">
              {capabilities.map((c) => (
                <li key={c.t} className="flex gap-4">
                  <span className="mt-0.5 text-primary [&_svg]:size-5">{c.icon}</span>
                  <div><p className="font-semibold">{c.t}</p><p className="text-sm text-ink-2">{c.d}</p></div>
                </li>
              ))}
            </ul>
          </div>
          <Card className="self-start">
            <p className="text-xs font-medium uppercase tracking-wider text-muted">Product preview · sample data</p>
            <p className="mt-3 leading-relaxed">
              RAG produced more guideline-consistent clinical answers than fine-tuning (87% vs 74%)
              <span className="mx-1 rounded bg-highlight px-1.5 py-0.5 text-xs font-semibold text-primary">1</span>.
            </p>
            <blockquote className="mt-4 border-l-2 border-link pl-3 text-sm text-ink-2">
              “RAG answers were judged factually consistent with the cited guideline in 87% of cases, compared with 74% for the fine-tuned model.”
              <footer className="mt-1 text-xs text-muted">Sample study, p. 1 · Abstract</footer>
            </blockquote>
            <div className="mt-4"><VerdictBadge v="supported" /></div>
          </Card>
        </section>

        <section id="privacy" className="border-t border-line bg-surface">
          <div className="mx-auto grid max-w-6xl gap-10 px-6 py-16 lg:grid-cols-2">
            <div>
              <h2 className="flex items-center gap-2 font-display text-3xl"><Lock className="size-6 text-primary" /> Your documents stay yours</h2>
              <p className="mt-4 text-ink-2">Uploaded files are visible only inside your workspace. Before anything is sent to an AI provider, settings show which one. Text found inside documents or web pages is treated as data and can never instruct the system to act.</p>
            </div>
            <div>
              <h2 className="font-display text-2xl">Questions</h2>
              <dl className="mt-4 divide-y divide-line">
                {faq.map(([q, a]) => (
                  <div key={q} className="py-3"><dt className="font-medium">{q}</dt><dd className="mt-1 text-sm text-ink-2">{a}</dd></div>
                ))}
              </dl>
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-6 py-16 text-center">
          <h2 className="font-display text-3xl">Start with one question.</h2>
          <div className="mt-6"><ButtonLink href="/signup" className="min-h-11 px-6">Start research <ArrowRight className="size-4" /></ButtonLink></div>
        </section>
      </main>

      <footer className="border-t border-line py-8 text-center text-sm text-muted">
        ResearchFlow AI · portfolio project · Phase 1 interface preview with sample data. It assists research; it does not replace expert judgment.
      </footer>
    </div>
  );
}
