import type { ModeId } from "./mock-data";

export interface ModeDef { id: ModeId; label: string; blurb: string; needsPlan: boolean; backendPhase: string }

// Modes from the requirements (MS §5.3). needsPlan = shows an editable plan for approval before running.
export const MODES: ModeDef[] = [
  { id: "auto", label: "Auto", blurb: "Picks the mode from your question and tells you why. You can change it before anything runs.", needsPlan: false, backendPhase: "Live" },
  { id: "quick", label: "Quick answer", blurb: "Fast answer with relevant citations.", needsPlan: false, backendPhase: "Live" },
  { id: "document", label: "Document research", blurb: "Answers only from the files you select.", needsPlan: false, backendPhase: "Live" },
  { id: "deep", label: "Deep research", blurb: "Proposes sub-questions for you to approve, searches your documents (and papers or the web if you choose), then checks every claim.", needsPlan: true, backendPhase: "Live" },
  { id: "academic", label: "Academic research", blurb: "Finds papers on OpenAlex, arXiv, Crossref, Semantic Scholar and PubMed, then answers with checked citations.", needsPlan: true, backendPhase: "Live" },
  { id: "comparative", label: "Comparative", blurb: "Compares technologies, products, studies or viewpoints side by side, with a checked comparison table.", needsPlan: true, backendPhase: "Live" },
  { id: "factcheck", label: "Fact check", blurb: "Labels a claim supported, contradicted, mixed or insufficient, with the passages for and against.", needsPlan: false, backendPhase: "Live" },
  { id: "technical", label: "Technical", blurb: "Documentation, code and algorithms. Upload source files; answers keep exact names and versions.", needsPlan: true, backendPhase: "Live" },
  { id: "data", label: "Data research", blurb: "Opens Data analysis: upload a CSV, Excel or JSON file; statistics, tests and charts are computed on the server.", needsPlan: false, backendPhase: "Live" },
];

export const modeById = (id: ModeId) => MODES.find((m) => m.id === id) ?? MODES[0];
