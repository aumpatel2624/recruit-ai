import type { RunName } from "../../data/types/matchingRun";
import { hrefFor } from "../../routing/routes";
import { LinkTabs } from "../../shared/LinkTabs";
import { RUN_LABELS, runsFor } from "./runNames";

/** Switch between the recorded runs of an order, or say where the Claude runs are. */
export function RunTabs({ reference, run, hasClaudeRun, page = "run" }: { reference: string; run: RunName; hasClaudeRun: boolean; page?: "run" | "shortlist" }) {
  if (!hasClaudeRun) {
    return <p className="run-note">Offline rules only. Claude ran live on three orders at the head of the queue; the inbox filter “Has a Claude run” lists them.</p>;
  }
  return <LinkTabs label="Recorded runs" tabs={runsFor(true).map((name) => ({ href: hrefFor(page, reference, name), label: RUN_LABELS[name], current: name === run }))} />;
}
