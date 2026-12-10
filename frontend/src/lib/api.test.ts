import { describe, expect, it } from "vitest";
import { parseDomains, parseSse } from "./api";

describe("parseSse", () => {
  it("reads event and JSON data, ignores heartbeats", () => {
    expect(parseSse('id: 3\nevent: report.delta\ndata: {"text":"Hi [1]"}')).toEqual({ event: "report.delta", data: { text: "Hi [1]" } });
    expect(parseSse(": heartbeat")).toBeNull();
  });
});

describe("parseDomains", () => {
  it("normalizes links and rejects non-domains", () => {
    expect(parseDomains("https://www.Nature.com/x, arxiv.org")).toEqual(["nature.com", "arxiv.org"]);
    expect(parseDomains("")).toEqual([]);
    expect(parseDomains("not a domain")).toBeNull();
  });
});
