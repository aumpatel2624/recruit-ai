import type { MatchingRunPage } from "../../data/types/matchingRun";

export interface RunTotals {
  rounds: number;
  queries: number;
  retrieved: number;
  scored: number;
  qualified: number;
  target: number;
  shortlisted: number;
  calls: number;
  inputTokens: number;
  outputTokens: number;
  costUsd: number;
  seconds: number;
}

/** The figures of one order's run, all counted from its trace and result. */
export function summarizeRun({ events, result }: MatchingRunPage): RunTotals {
  const of = (step: string) => events.filter((e) => e.step === step);
  const sum = (list: { data: Record<string, any> }[], key: string) => list.reduce((total, e) => total + (e.data[key] ?? 0), 0);
  const calls = of("llm.call").filter((e) => !e.data.cached);
  return {
    rounds: of("quality.judge").length,
    queries: of("retrieve.query").length,
    retrieved: sum(of("retrieve.done"), "new"),
    scored: result.scored,
    qualified: result.qualified,
    target: result.target,
    shortlisted: result.shortlist.length,
    calls: calls.length,
    inputTokens: sum(calls, "input_tokens"),
    outputTokens: sum(calls, "output_tokens"),
    costUsd: sum(calls, "cost_usd"),
    seconds: sum(of("order.end"), "seconds"),
  };
}
