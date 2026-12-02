import { describe, expect, it } from "vitest";
import type { EvaluationReport } from "../src/data/types/evaluation";
import type { InboxOrder } from "../src/data/types/jobOrder";
import { headToHead } from "../src/features/evaluation/headToHead";
import { filterOrders } from "../src/features/inbox/inboxFilters";
import { rawTerms, splitByTerms } from "../src/features/parser/rawTerms";
import { tracedText } from "../src/format/tracedText";
import { readBuilt } from "./support/builtData";

describe("evaluation headline", () => {
  it("puts each weak result of the committed report beside the strong one", () => {
    const pairs = headToHead(readBuilt<EvaluationReport>("evaluation.json"));
    expect(pairs.map((p) => [p.weak.text, p.strong.text])).toEqual([
      ["22.7%, 6 of 16 orders found", "100.0%, 42 of 42 orders found"],
      ["9.1%", "98.6%"],
      ["22 of 32", "5 of 32"],
      ["10 of 20", "20 of 20"],
      ["18 of 20", "20 of 20"],
    ]);
  });
});

describe("inbox", () => {
  const { orders } = readBuilt<{ orders: InboxOrder[] }>("inbox.json");

  it("keeps VMS orders at the head of the queue", () => {
    const vms = filterOrders(orders, "vms", "");
    expect(vms.map((o) => o.position)).toEqual(vms.map((_, i) => i + 1));
  });

  it("combines a filter with every search word", () => {
    expect(filterOrders(orders, "claude", "")).toHaveLength(3);
    expect(filterOrders(orders, "all", "veeva corvanta").every((o) => o.client === "Corvanta Biologics")).toBe(true);
    expect(filterOrders(orders, "gaps", "").map((o) => o.reference)).toEqual(["COR-6885"]);
  });
});

describe("source marking", () => {
  it("takes the wording a field was read from, and nothing for a missing field", () => {
    expect(rawTerms({ value: ["Kubernetes"], status: "parsed", origin: "body", raw: ["K8s"] })).toEqual(["K8s"]);
    expect(rawTerms({ value: null, status: "not_found", origin: null, raw: null })).toEqual([]);
  });

  it("marks a short term only as a whole word", () => {
    expect(splitByTerms("2 years, 12 posts", ["2"]).filter((p) => p.hit)).toEqual([{ text: "2", hit: true }]);
  });

  it("says when a traced text was cut by the pipeline", () => {
    expect(tracedText("short", 500)).toBe("short");
    expect(tracedText("x".repeat(500), 500)).toContain("first 500 characters");
  });
});
