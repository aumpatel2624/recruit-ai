import type { EvaluationReport } from "../../data/types/evaluation";
import type { MatchingRunPage } from "../../data/types/matchingRun";
import { useJsonData } from "../../data/useJsonData";
import { Panel } from "../../shared/Panel";
import { comparisonRows } from "./comparisonRows";
import { RankComparison } from "./RankComparison";
import { summarizeRun } from "./summarizeRun";
import { TruthNote } from "./TruthNote";

/** The offline rules and the live Claude run on the same order, side by side. */
export function BackendComparison({ reference }: { reference: string }) {
  const rules = useJsonData<MatchingRunPage>(`runs/rules-same-orders/${reference}.json`);
  const claude = useJsonData<MatchingRunPage>(`runs/claude/${reference}.json`);
  const report = useJsonData<EvaluationReport>("evaluation.json");
  if (rules.status !== "ready" || claude.status !== "ready") return null;
  const rows = comparisonRows(summarizeRun(rules.data), summarizeRun(claude.data));
  const judged = report.status === "ready" ? report.data.claude.comparison.find((c) => c.client_ref === reference) : undefined;
  return (
    <Panel title="Offline rules against Claude" meta="Same order, same candidate database, recorded traces">
      <div className="comparison">
        <div className="table-scroll">
          <table className="table">
            <thead>
              <tr><th scope="col">Measure</th><th scope="col" className="num">Rules</th><th scope="col" className="num">Claude</th></tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.name}><th scope="row">{row.name}</th><td className="num">{row.rules}</td><td className="num">{row.claude}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
        <RankComparison rules={rules.data.result.shortlist} claude={claude.data.result.shortlist} />
      </div>
      {judged && <TruthNote judged={judged} />}
    </Panel>
  );
}
