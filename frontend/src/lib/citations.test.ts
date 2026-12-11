import { describe, expect, it } from "vitest";
import { formatCitation, toBibTeX } from "./citations";
import { DOCUMENTS } from "./mock-data";
import { buildRunEvents } from "./mock-api";

const d1 = DOCUMENTS[0]; // three authors
const d2 = DOCUMENTS[1]; // two authors

describe("citations", () => {
  it("formats APA with ampersand before last author", () => {
    expect(formatCitation(d1, "APA")).toBe(
      "Varma, A., Okafor, L., & Lindqvist, S. (2025). Retrieval-Grounded Clinical Question Answering: A Controlled Comparison. Sample Journal of Medical Informatics. https://doi.org/10.0000/sample.0001",
    );
  });
  it("formats IEEE with index", () => {
    expect(formatCitation(d2, "IEEE", 2)).toMatch(/^\[2\] M\. Haddad, J\. Pereira, "When Fine-Tuning Wins/);
  });
  it("uses et al in MLA for three or more authors", () => {
    expect(formatCitation(d1, "MLA")).toMatch(/^Varma, A\., et al\. "/);
  });
  it("produces BibTeX with key and doi", () => {
    const b = toBibTeX(d1);
    expect(b.startsWith("@article{varma2025,")).toBe(true);
    expect(b).toContain("doi = {10.0000/sample.0001}");
  });
});

describe("mock run events", () => {
  it("emits ordered ids, a failure+retry for the failing task, and ends with run_completed", () => {
    const ev = buildRunEvents(["a", "b", "c"], 1);
    expect(ev.map((e) => e.id)).toEqual(ev.map((_, i) => i + 1));
    const types = ev.filter((e) => e.task === 1).map((e) => e.type);
    expect(types).toEqual(["task_started", "task_failed", "task_retrying", "source_found", "task_completed"]);
    expect(ev[ev.length - 1].type).toBe("run_completed");
  });
});

import { deriveTasks } from "./mock-api";

describe("deriveTasks", () => {
  it("reflects failure then retry then completion as events are applied", () => {
    const ev = buildRunEvents(["a", "b"], 1);
    const failedId = ev.find((e) => e.type === "task_failed")!.id;
    expect(deriveTasks(["a", "b"], ev, failedId).tasks.map((t) => t.state)).toEqual(["completed", "failed"]);
    const all = deriveTasks(["a", "b"], ev, ev.length);
    expect(all.tasks.every((t) => t.state === "completed")).toBe(true);
    expect(all.done).toBe(true);
    expect(deriveTasks(["a", "b"], ev, 0).tasks.every((t) => t.state === "queued")).toBe(true);
  });
});

describe("csvCell", () => {
  it("quotes and defuses formulas", async () => {
    const { csvCell } = await import("./citations");
    expect(csvCell('say "hi"')).toBe('"say ""hi"""');
    expect(csvCell("=HYPERLINK(1)")).toBe(`"'=HYPERLINK(1)"`);
    expect(csvCell("-5")).toBe(`"'-5"`);
  });
});
