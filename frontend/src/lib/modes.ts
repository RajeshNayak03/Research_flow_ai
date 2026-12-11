import type { ModeId } from "./mock-data";

export interface ModeDef { id: ModeId; label: string; blurb: string; needsPlan: boolean; backendPhase: string }

// Modes from the requirements (MS §5.3). needsPlan = shows an editable plan for approval before running.
export const MODES: ModeDef[] = [
  { id: "quick", label: "Quick answer", blurb: "Fast answer with relevant citations.", needsPlan: false, backendPhase: "Live" },
  { id: "document", label: "Document research", blurb: "Answers only from the files you select.", needsPlan: false, backendPhase: "Live" },
  { id: "deep", label: "Deep research", blurb: "Proposes sub-questions for you to approve, searches your documents (and papers or the web if you choose), then checks every claim.", needsPlan: true, backendPhase: "Live" },
  { id: "academic", label: "Academic research", blurb: "Finds papers on OpenAlex, arXiv, Crossref and Semantic Scholar, then answers with checked citations.", needsPlan: true, backendPhase: "Live" },
  { id: "comparative", label: "Comparative", blurb: "Compare technologies, products, studies or viewpoints.", needsPlan: true, backendPhase: "Phase 3A" },
  { id: "factcheck", label: "Fact check", blurb: "Labels a claim supported, contradicted, mixed or insufficient, with the passages for and against.", needsPlan: false, backendPhase: "Live" },
  { id: "technical", label: "Technical", blurb: "Documentation, algorithms and technical comparisons.", needsPlan: true, backendPhase: "Phase 3A" },
  { id: "data", label: "Data research", blurb: "Analyze datasets, statistics and charts.", needsPlan: true, backendPhase: "Phase 3B" },
];

export const modeById = (id: ModeId) => MODES.find((m) => m.id === id) ?? MODES[0];
