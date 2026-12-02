import { describe, expect, it } from "vitest";
import { hrefFor, parseRoute } from "../src/routing/routes";

describe("hash routes", () => {
  it("opens the inbox when the address has no route", () => {
    expect(parseRoute("")).toEqual({ page: "inbox" });
    expect(parseRoute("#/")).toEqual({ page: "inbox" });
  });

  it("reads back every link it writes", () => {
    expect(parseRoute(hrefFor("parser", "QUE-6279"))).toEqual({ page: "parser", reference: "QUE-6279" });
    expect(parseRoute(hrefFor("run", "BRI-7594", "claude"))).toEqual({ page: "run", reference: "BRI-7594", run: "claude" });
    expect(parseRoute(hrefFor("shortlist", "COR-6885", "rules"))).toEqual({ page: "shortlist", reference: "COR-6885", run: "rules" });
    expect(parseRoute(hrefFor("ingestion", "CAND-0150"))).toEqual({ page: "ingestion", resume: "CAND-0150" });
  });

  it("refuses unknown pages, unknown runs and references that could leave the data folder", () => {
    for (const hash of ["#/nowhere", "#/run/BRI-7594/other", "#/parser/..", "#/ingestion/a%2Fb", "#/about/x"]) {
      expect(parseRoute(hash)).toEqual({ page: "missing" });
    }
  });
});
