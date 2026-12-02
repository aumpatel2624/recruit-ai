import type { RunName } from "../../data/types/matchingRun";

export const RUN_LABELS: Record<RunName, string> = {
  rules: "Offline rules",
  claude: "Claude, live run",
  "rules-same-orders": "Rules, same settings as Claude",
};

export const RUN_ORDER: RunName[] = ["rules", "claude", "rules-same-orders"];

/** The runs recorded for an order: the Claude run and its paired rules run cover three orders. */
export function runsFor(hasClaudeRun: boolean): RunName[] {
  return hasClaudeRun ? RUN_ORDER : ["rules"];
}
