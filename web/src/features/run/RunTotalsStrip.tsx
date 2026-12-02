import { count, duration, usd } from "../../format/formatValues";
import { StatStrip } from "../../shared/StatStrip";
import type { RunTotals } from "./summarizeRun";

export function RunTotalsStrip({ totals }: { totals: RunTotals }) {
  return (
    <StatStrip
      label="Run totals"
      stats={[
        { label: "Rounds", value: totals.rounds, note: `${totals.queries} queries` },
        { label: "Retrieved", value: totals.retrieved, note: `${totals.scored} scored` },
        { label: "Qualified", value: totals.qualified, note: `target ${totals.target}, ${totals.shortlisted} shortlisted` },
        { label: "Model calls", value: totals.calls, note: totals.calls ? `${count(totals.inputTokens)} tokens in, ${count(totals.outputTokens)} out` : "0 tokens: no language model" },
        { label: "Cost", value: usd(totals.costUsd), note: totals.calls ? "SDK estimate, not a bill" : "offline" },
        { label: "Time", value: duration(totals.seconds), note: "for this order" },
      ]}
    />
  );
}
