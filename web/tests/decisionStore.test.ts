import { beforeEach, describe, expect, it, vi } from "vitest";
import { decisionStore, parseDecisions } from "../src/features/shortlist/decisionStore";

beforeEach(() => window.localStorage.clear());

describe("recruiter decisions", () => {
  it("records, replaces and withdraws a decision", () => {
    decisionStore.toggle("run/A", "accept");
    expect(parseDecisions(decisionStore.read())).toEqual({ "run/A": "accept" });
    decisionStore.toggle("run/A", "reject");
    expect(parseDecisions(decisionStore.read())).toEqual({ "run/A": "reject" });
    decisionStore.toggle("run/A", "reject");
    expect(parseDecisions(decisionStore.read())).toEqual({});
  });

  it("clears only the keys it is given", () => {
    decisionStore.toggle("one/A", "accept");
    decisionStore.toggle("two/B", "reject");
    decisionStore.clear(["one/A"]);
    expect(parseDecisions(decisionStore.read())).toEqual({ "two/B": "reject" });
  });

  it("tells subscribers about a change", () => {
    const listener = vi.fn();
    const unsubscribe = decisionStore.subscribe(listener);
    decisionStore.toggle("run/A", "accept");
    unsubscribe();
    decisionStore.toggle("run/A", "accept");
    expect(listener).toHaveBeenCalledTimes(1);
  });

  it("ignores stored text that is not a set of decisions", () => {
    for (const stored of ["", "not json", "[1]", "null", '{"A":"maybe"}']) expect(parseDecisions(stored)).toEqual({});
  });
});
