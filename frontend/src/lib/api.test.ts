import { describe, expect, it } from "vitest";
import { parseSse } from "./api";

describe("parseSse", () => {
  it("reads event and JSON data, ignores heartbeats", () => {
    expect(parseSse('id: 3\nevent: report.delta\ndata: {"text":"Hi [1]"}')).toEqual({ event: "report.delta", data: { text: "Hi [1]" } });
    expect(parseSse(": heartbeat")).toBeNull();
  });
});
