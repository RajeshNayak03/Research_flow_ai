/*
 * SAMPLE DATA for the Phase 1 interface. Every author, title, DOI, number and passage below is
 * fictional and exists only to show how the UI behaves. Phase 2 replaces this file with the real API.
 * DOIs use the reserved-looking prefix 10.0000 so they can never be mistaken for real papers.
 */

export type ModeId = "auto" | "quick" | "deep" | "academic" | "document" | "comparative" | "data" | "factcheck" | "technical";

// Source states from UI_UX_REQUIREMENTS §14.
export type DocStatus = "uploaded" | "validating" | "parsing" | "indexing" | "ready" | "failed" | "restricted";

export interface Passage { id: string; text: string; section: string }
export interface DocPage { n: number; passages: Passage[] }
export interface SourceDoc {
  id: string;
  projectId: string;
  title: string;
  authors: string[];
  year: number;
  venue: string;
  doi?: string;
  url?: string;
  kind: "pdf" | "docx" | "txt" | "url" | "csv" | "paper" | "web";
  sourceType: "Peer-reviewed" | "Preprint" | "Report" | "Web" | "Dataset" | "Upload";
  status: DocStatus;
  sizeKb: number;
  addedAt: string;
  pages: DocPage[];
}

export interface Project {
  id: string;
  name: string;
  description: string;
  updatedAt: string;
  sessions: number;
  documents: number;
  reports: number;
}

export type Verdict = "supported" | "mixed" | "contradicted" | "insufficient";

export interface Claim { id: string; text: string; verdict: Verdict; evidence: string[]; note: string }
export interface AnswerSegment { text: string; cite?: string[]; interpretation?: boolean }
export interface CannedResult { keywords: string[]; title: string; answer: AnswerSegment[]; claims: Claim[]; plan: string[]; limitations: string[] }

export const PROJECTS: Project[] = [
  { id: "p-rag-health", name: "RAG vs fine-tuning in healthcare AI", description: "Compare grounding approaches for clinical question answering.", updatedAt: "2026-12-09", sessions: 4, documents: 4, reports: 1 },
  { id: "p-ai-jobs", name: "Generative AI and employment in India", description: "Studies, statistics and conflicting conclusions on job impact.", updatedAt: "2026-12-07", sessions: 2, documents: 2, reports: 1 },
  { id: "p-battery", name: "Battery recycling methods", description: "Hydrometallurgy vs direct recycling — cost and recovery rates.", updatedAt: "2026-11-28", sessions: 1, documents: 1, reports: 0 },
];

export const DOCUMENTS: SourceDoc[] = [
  {
    id: "d-1", projectId: "p-rag-health", title: "Retrieval-Grounded Clinical Question Answering: A Controlled Comparison",
    authors: ["A. Varma", "L. Okafor", "S. Lindqvist"], year: 2025, venue: "Sample Journal of Medical Informatics", doi: "10.0000/sample.0001",
    kind: "pdf", sourceType: "Peer-reviewed", status: "ready", sizeKb: 1840, addedAt: "2026-12-02",
    pages: [
      { n: 1, passages: [
        { id: "d-1-p1-a", section: "Abstract", text: "We compare retrieval-augmented generation (RAG) with parameter-efficient fine-tuning on 1,200 clinical questions drawn from three hospital guideline collections." },
        { id: "d-1-p1-b", section: "Abstract", text: "RAG answers were judged factually consistent with the cited guideline in 87% of cases, compared with 74% for the fine-tuned model." },
      ] },
      { n: 4, passages: [
        { id: "d-1-p4-a", section: "Results", text: "When guidelines were updated after training, the fine-tuned model repeated superseded dosage recommendations in 19 of 120 affected questions, while RAG reflected the updated text in all but 3." },
        { id: "d-1-p4-b", section: "Results", text: "Median latency was 2.8 s for RAG and 1.1 s for the fine-tuned model on the same hardware." },
      ] },
      { n: 7, passages: [
        { id: "d-1-p7-a", section: "Limitations", text: "All questions were in English and drawn from two countries; results may not transfer to other languages or care settings." },
      ] },
    ],
  },
  {
    id: "d-2", projectId: "p-rag-health", title: "When Fine-Tuning Wins: Style, Format and Domain Vocabulary in Clinical Summaries",
    authors: ["M. Haddad", "J. Pereira"], year: 2024, venue: "Sample Conference on Health NLP", doi: "10.0000/sample.0002",
    kind: "pdf", sourceType: "Peer-reviewed", status: "ready", sizeKb: 960, addedAt: "2026-12-03",
    pages: [
      { n: 2, passages: [
        { id: "d-2-p2-a", section: "Introduction", text: "Fine-tuned models produced discharge summaries that clinicians rated as better formatted and more consistent in terminology than prompted baselines." },
      ] },
      { n: 5, passages: [
        { id: "d-2-p5-a", section: "Results", text: "On factual recall of patient-specific details, the fine-tuned model and a retrieval-augmented baseline performed within two percentage points of each other." },
        { id: "d-2-p5-b", section: "Discussion", text: "We argue that fine-tuning and retrieval address different failure modes and are complementary rather than competing." },
      ] },
    ],
  },
  {
    id: "d-3", projectId: "p-rag-health", title: "Hospital AI Deployment Survey 2026 (internal notes)",
    authors: ["Project owner"], year: 2026, venue: "Uploaded document", kind: "docx", sourceType: "Upload", status: "indexing", sizeKb: 220, addedAt: "2026-12-09",
    pages: [{ n: 1, passages: [{ id: "d-3-p1-a", section: "Notes", text: "Indexing — passages appear here once parsing and indexing finish." }] }],
  },
  {
    id: "d-4", projectId: "p-ai-jobs", title: "Automation Exposure of Indian Occupations: A Task-Based Estimate",
    authors: ["R. Iyer", "P. Sen"], year: 2025, venue: "Sample Economic Review", doi: "10.0000/sample.0004",
    kind: "pdf", sourceType: "Preprint", status: "ready", sizeKb: 2310, addedAt: "2026-12-05",
    pages: [
      { n: 3, passages: [
        { id: "d-4-p3-a", section: "Findings", text: "We estimate that 24% of tasks in formal-sector occupations are highly exposed to generative AI, concentrated in clerical and customer-support roles." },
      ] },
      { n: 9, passages: [
        { id: "d-4-p9-a", section: "Discussion", text: "Exposure is not displacement: historical adoption suggests task reallocation within roles is more common than job loss in the first five years." },
      ] },
    ],
  },
  {
    id: "d-5", projectId: "p-ai-jobs", title: "Employment Outcomes Dataset 2018–2025 (sample)",
    authors: ["Sample statistics office"], year: 2026, venue: "Public dataset", kind: "csv", sourceType: "Dataset", status: "failed", sizeKb: 5400, addedAt: "2026-12-06",
    pages: [{ n: 1, passages: [{ id: "d-5-p1-a", section: "Error", text: "Parsing failed: column 'region' has mixed types in rows 1,204–1,377. Fix the file and re-upload, or retry." }] }],
  },
  {
    id: "d-6", projectId: "p-battery", title: "Direct Cathode Recycling at Pilot Scale",
    authors: ["K. Tanaka", "E. Moreau"], year: 2025, venue: "Sample Journal of Clean Processes", doi: "10.0000/sample.0006",
    kind: "url", url: "https://example.org/sample-direct-recycling", sourceType: "Web", status: "ready", sizeKb: 140, addedAt: "2026-11-27",
    pages: [{ n: 1, passages: [{ id: "d-6-p1-a", section: "Summary", text: "Direct recycling recovered 91% of cathode material at pilot scale, with lower energy use than hydrometallurgical routes." }] }],
  },
  {
    id: "d-7", projectId: "p-rag-health", title: "Large Language Models in Hospital Workflows: A Review",
    authors: ["T. Brennan", "Y. Nakamura"], year: 2026, venue: "Sample Subscription Journal", doi: "10.0000/sample.0007",
    kind: "url", url: "https://example.org/sample-paywalled-review", sourceType: "Peer-reviewed", status: "restricted", sizeKb: 0, addedAt: "2026-12-08",
    pages: [{ n: 1, passages: [{ id: "d-7-p1-a", section: "Access", text: "Full text is behind a paywall. Only title, authors and abstract metadata were read; nothing from the full text is used as evidence." }] }],
  },
];

export interface Report { id: string; projectId: string; title: string; template: string; updatedAt: string; resultIndex: number }
export const REPORTS: Report[] = [
  { id: "r-1", projectId: "p-rag-health", title: "RAG vs fine-tuning for clinical QA — draft", template: "Comparative analysis", updatedAt: "2026-12-09", resultIndex: 0 },
  { id: "r-2", projectId: "p-ai-jobs", title: "Generative AI and jobs in India — brief", template: "Executive brief", updatedAt: "2026-12-07", resultIndex: 1 },
];

export function findPassage(id: string): { doc: SourceDoc; page: DocPage; passage: Passage } | undefined {
  for (const doc of DOCUMENTS)
    for (const page of doc.pages)
      for (const passage of page.passages) if (passage.id === id) return { doc, page, passage };
  return undefined;
}

export const CANNED_RESULTS: CannedResult[] = [
  {
    keywords: ["rag", "fine-tun", "health", "clinical", "retrieval"],
    title: "RAG vs fine-tuning for healthcare AI",
    plan: [
      "Define comparison criteria: accuracy, freshness, cost, latency, data needs",
      "Retrieve controlled comparisons of RAG and fine-tuning in clinical QA",
      "Extract reported metrics and study limitations",
      "Check for conflicting conclusions across studies",
      "Synthesize findings into a cited comparison",
    ],
    answer: [
      { text: "In the reviewed sample studies, retrieval-augmented generation produced more guideline-consistent clinical answers than fine-tuning (87% vs 74%)", cite: ["d-1-p1-b"] },
      { text: ", and it handled guideline updates far better, because the model reads the current text instead of relying on what it memorized during training.", cite: ["d-1-p4-a"] },
      { text: " Fine-tuning still has clear strengths: clinicians rated fine-tuned summaries as better formatted and more consistent in terminology", cite: ["d-2-p2-a"] },
      { text: ", and it answered faster (1.1 s vs 2.8 s median).", cite: ["d-1-p4-b"] },
      { text: " The evidence is mixed on patient-specific factual recall, where one study found the two approaches within two percentage points of each other.", cite: ["d-2-p5-a"] },
      { text: " Both sets of authors suggest the approaches are complementary rather than competing.", cite: ["d-2-p5-b"] },
      { text: " For frequently updated clinical guidance, retrieval looks like the safer default, with fine-tuning reserved for output format and style.", interpretation: true },
    ],
    claims: [
      { id: "c-1", text: "RAG answers were more guideline-consistent than fine-tuned answers.", verdict: "supported", evidence: ["d-1-p1-b"], note: "Single controlled study; English-only questions." },
      { id: "c-2", text: "RAG reflects updated guidelines better than fine-tuning.", verdict: "supported", evidence: ["d-1-p4-a"], note: "Directly measured on 120 affected questions." },
      { id: "c-3", text: "Fine-tuning gives better formatting and terminology consistency.", verdict: "supported", evidence: ["d-2-p2-a"], note: "Clinician ratings; subjective measure." },
      { id: "c-4", text: "RAG is more accurate on patient-specific factual recall.", verdict: "mixed", evidence: ["d-1-p1-b", "d-2-p5-a"], note: "Studies measure different tasks; difference within 2 points in one study." },
      { id: "c-5", text: "RAG results transfer to non-English care settings.", verdict: "insufficient", evidence: ["d-1-p7-a"], note: "Authors explicitly list this as a limitation." },
    ],
    limitations: [
      "Only two sample studies were in scope; this is not an exhaustive review.",
      "Both studies are English-language and from a small number of countries.",
      "Metrics differ between studies, so numbers are not directly comparable.",
    ],
  },
  {
    keywords: ["employ", "job", "india", "work", "labour", "labor"],
    title: "Generative AI and employment in India",
    plan: [
      "Investigate historical employment trends",
      "Identify jobs affected by AI automation",
      "Analyze newly emerging job opportunities",
      "Compare findings across countries",
      "Identify conflicting research conclusions",
      "Generate an evidence-backed report",
    ],
    answer: [
      { text: "One sample task-based study estimates that about a quarter of formal-sector tasks in India are highly exposed to generative AI, mostly in clerical and customer-support roles.", cite: ["d-4-p3-a"] },
      { text: " The same authors stress that exposure is not the same as job loss: in past technology waves, work was more often reshuffled within roles than eliminated in the first few years.", cite: ["d-4-p9-a"] },
      { text: " The national outcomes dataset could not be analyzed because it failed to parse, so no employment trend figures are reported here." },
    ],
    claims: [
      { id: "c-6", text: "About 24% of formal-sector tasks are highly exposed to generative AI.", verdict: "supported", evidence: ["d-4-p3-a"], note: "Preprint; not yet peer-reviewed." },
      { id: "c-7", text: "Generative AI will cause large-scale job losses in India within five years.", verdict: "contradicted", evidence: ["d-4-p9-a"], note: "The cited source argues reallocation is more common than displacement." },
      { id: "c-8", text: "Employment in exposed occupations fell between 2018 and 2025.", verdict: "insufficient", evidence: [], note: "Dataset failed to parse; claim cannot be checked." },
    ],
    limitations: [
      "The main dataset failed to parse; trend analysis is missing.",
      "The key estimate comes from a preprint.",
    ],
  },
];

export function pickResult(question: string): CannedResult {
  const q = question.toLowerCase();
  return CANNED_RESULTS.find((r) => r.keywords.some((k) => q.includes(k))) ?? CANNED_RESULTS[0];
}

export const USAGE = [
  { day: "Dec 4", quick: 6, deep: 1, tokens: 18 },
  { day: "Dec 5", quick: 9, deep: 2, tokens: 31 },
  { day: "Dec 6", quick: 4, deep: 0, tokens: 9 },
  { day: "Dec 7", quick: 7, deep: 3, tokens: 42 },
  { day: "Dec 8", quick: 11, deep: 1, tokens: 27 },
  { day: "Dec 9", quick: 8, deep: 2, tokens: 35 },
  { day: "Dec 10", quick: 5, deep: 1, tokens: 16 },
];

export const GRAPH = {
  nodes: [
    { id: "t-rag", label: "Retrieval-augmented generation", type: "concept" },
    { id: "t-ft", label: "Fine-tuning", type: "concept" },
    { id: "t-clin", label: "Clinical QA", type: "concept" },
    { id: "d-1", label: "Varma et al. 2025", type: "paper" },
    { id: "d-2", label: "Haddad & Pereira 2024", type: "paper" },
    { id: "a-varma", label: "A. Varma", type: "author" },
    { id: "a-haddad", label: "M. Haddad", type: "author" },
    { id: "f-fresh", label: "Handles guideline updates", type: "finding" },
    { id: "f-format", label: "Better formatting", type: "finding" },
    { id: "o-hosp", label: "Sample University Hospital", type: "organization" },
  ],
  edges: [
    { source: "d-1", target: "t-rag", label: "evaluates", evidence: "d-1-p1-a" },
    { source: "d-1", target: "t-ft", label: "evaluates", evidence: "d-1-p1-a" },
    { source: "d-1", target: "t-clin", label: "studies", evidence: "d-1-p1-a" },
    { source: "d-2", target: "t-ft", label: "evaluates", evidence: "d-2-p2-a" },
    { source: "a-varma", target: "d-1", label: "wrote", evidence: "d-1-p1-a" },
    { source: "a-haddad", target: "d-2", label: "wrote", evidence: "d-2-p2-a" },
    { source: "d-1", target: "f-fresh", label: "reports", evidence: "d-1-p4-a" },
    { source: "d-2", target: "f-format", label: "reports", evidence: "d-2-p2-a" },
    { source: "f-fresh", target: "t-rag", label: "about", evidence: "d-1-p4-a" },
    { source: "f-format", target: "t-ft", label: "about", evidence: "d-2-p2-a" },
    { source: "a-varma", target: "o-hosp", label: "affiliated with", evidence: "d-1-p1-a" },
  ],
};
