import type { SourceDoc } from "./mock-data";

export type CitationStyle = "APA" | "IEEE" | "MLA" | "Harvard" | "Chicago";
export const STYLES: CitationStyle[] = ["APA", "IEEE", "MLA", "Harvard", "Chicago"];

// shortcut: hand-rolled formats for the UI preview; Phase 3A switches to CSL styles via citeproc.
const last = (a: string) => a.split(" ").slice(-1)[0];
const initials = (a: string) => a.split(" ").slice(0, -1).join(" ");

function authorList(authors: string[], style: CitationStyle): string {
  if (style === "IEEE") return authors.join(", ");
  if (style === "APA") {
    const fmt = authors.map((a) => `${last(a)}, ${initials(a)}`);
    return fmt.length > 1 ? `${fmt.slice(0, -1).join(", ")}, & ${fmt[fmt.length - 1]}` : fmt[0];
  }
  const [first, ...rest] = authors;
  const head = `${last(first)}, ${initials(first)}`;
  if (rest.length === 0) return head;
  if (style === "MLA" && authors.length > 2) return `${head}, et al`;
  return `${head}, ${rest.slice(0, -1).join(", ")}${rest.length > 1 ? "," : ""} and ${rest[rest.length - 1]}`;
}

export function formatCitation(d: SourceDoc, style: CitationStyle, index = 1): string {
  const a = authorList(d.authors, style);
  const doi = d.doi ? ` https://doi.org/${d.doi}` : d.url ? ` ${d.url}` : "";
  switch (style) {
    case "APA": return `${a} (${d.year}). ${d.title}. ${d.venue}.${doi}`;
    case "IEEE": return `[${index}] ${a}, "${d.title}," ${d.venue}, ${d.year}.${doi}`;
    case "MLA": return `${a}. "${d.title}." ${d.venue}, ${d.year}.${doi}`;
    case "Harvard": return `${a} (${d.year}) '${d.title}', ${d.venue}.${doi}`;
    case "Chicago": return `${a}. ${d.year}. "${d.title}." ${d.venue}.${doi}`;
  }
}

export function toBibTeX(d: SourceDoc): string {
  const key = `${last(d.authors[0]).toLowerCase()}${d.year}`;
  const fields = [
    `  title = {${d.title}}`,
    `  author = {${d.authors.join(" and ")}}`,
    `  year = {${d.year}}`,
    `  journal = {${d.venue}}`,
    d.doi && `  doi = {${d.doi}}`,
    d.url && `  url = {${d.url}}`,
  ].filter(Boolean);
  return `@article{${key},\n${fields.join(",\n")}\n}`;
}

export function toRIS(d: SourceDoc): string {
  return [
    `TY  - ${d.sourceType === "Web" ? "ELEC" : "JOUR"}`,
    ...d.authors.map((a) => `AU  - ${a}`),
    `TI  - ${d.title}`, `PY  - ${d.year}`, `JO  - ${d.venue}`,
    d.doi && `DO  - ${d.doi}`, d.url && `UR  - ${d.url}`, "ER  - ",
  ].filter(Boolean).join("\n");
}

export function download(name: string, content: string, type = "text/plain") {
  const url = URL.createObjectURL(new Blob([content], { type }));
  Object.assign(document.createElement("a"), { href: url, download: name }).click();
  URL.revokeObjectURL(url);
}

/** One CSV cell, quoted; a leading = + - @ is defused so a spreadsheet never runs it as a formula (API §11). */
export const csvCell = (v: string) => `"${(/^[=+\-@\t\r]/.test(v) ? "'" + v : v).replace(/"/g, '""')}"`;
