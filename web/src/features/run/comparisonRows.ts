import { count, duration, usd } from "../../format/formatValues";
import type { RunTotals } from "./summarizeRun";

const ROWS: [string, (t: RunTotals) => string][] = [
  ["Rounds", (t) => count(t.rounds)],
  ["Queries", (t) => count(t.queries)],
  ["People retrieved", (t) => count(t.retrieved)],
  ["Scored", (t) => count(t.scored)],
  ["Qualified", (t) => count(t.qualified)],
  ["Shortlisted", (t) => count(t.shortlisted)],
  ["Model calls", (t) => count(t.calls)],
  ["Input tokens", (t) => count(t.inputTokens)],
  ["Output tokens", (t) => count(t.outputTokens)],
  ["Cost, SDK estimate", (t) => usd(t.costUsd)],
  ["Time", (t) => duration(t.seconds)],
];

export function comparisonRows(rules: RunTotals, claude: RunTotals) {
  return ROWS.map(([name, format]) => ({ name, rules: format(rules), claude: format(claude) }));
}
