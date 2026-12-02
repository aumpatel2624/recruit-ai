import { describe, expect, it } from "vitest";
import type { MatchingRunPage } from "../src/data/types/matchingRun";
import { buildTimeline, eventOf } from "../src/features/run/buildTimeline";
import { candidateFates } from "../src/features/run/candidateFates";
import { summarizeRun } from "../src/features/run/summarizeRun";
import { readBuilt } from "./support/builtData";

const thin = readBuilt<MatchingRunPage>("runs/rules/COR-6885.json");
const claude = readBuilt<MatchingRunPage>("runs/claude/BRI-7594.json");

describe("agent run replay", () => {
  it("keeps every trace event, in order, in a stage or as a model call", () => {
    for (const page of [thin, claude]) {
      const stages = buildTimeline(page.events);
      const placed = stages.flatMap((s) => [...s.events, ...s.calls]).map((e) => e.seq);
      expect([...placed].sort((a, b) => a - b)).toEqual(page.events.map((e) => e.seq));
    }
  });

  it("shows each retry of a thin order and ends with search strings and the outcome", () => {
    const stages = buildTimeline(thin.events);
    expect(stages[0].kind).toBe("brief");
    expect(stages.filter((s) => s.kind === "retry").map((s) => s.round)).toEqual([1, 2, 3]);
    expect(stages.some((s) => s.kind === "external")).toBe(true);
    expect(eventOf(stages.at(-1)!, "order.end")).toBeDefined();
  });

  it("attaches the model calls to the plan and score stages of a Claude run", () => {
    const withCalls = buildTimeline(claude.events).filter((s) => s.calls.length);
    expect(withCalls.map((s) => s.kind)).toEqual(["plan", "score"]);
  });

  it("totals rounds, tokens and cost from the trace", () => {
    expect(summarizeRun(thin)).toMatchObject({ rounds: 4, calls: 0, costUsd: 0, qualified: 7, target: 10 });
    const totals = summarizeRun(claude);
    expect(totals).toMatchObject({ calls: 2, inputTokens: 7355, outputTokens: 2004 });
    expect(totals.costUsd).toBeCloseTo(0.0989, 4);
  });

  it("gives every retrieved person one fate per round", () => {
    const pools = candidateFates(thin.events);
    expect(pools.map((p) => p.people.length)).toEqual([50, 7, 50, 9]);
    const shortlisted = pools.flatMap((p) => p.people).filter((p) => p.fate === "shortlisted");
    expect(shortlisted).toHaveLength(thin.result.shortlist.length);
    expect(pools[1].people.every((p) => p.fate === "seen")).toBe(true);
  });
});
