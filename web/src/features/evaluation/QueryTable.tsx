import type { EvaluationReport } from "../../data/types/evaluation";
import { DataTable } from "./DataTable";
import { SEARCH_MODES } from "./searchModes";

export function QueryTable({ queries }: { queries: EvaluationReport["queries"]["queries"] }) {
  return (
    <details>
      <summary>Precision@10 of each of the {queries.length} queries</summary>
      <DataTable
        caption="Query by query"
        textColumns={[1]}
        head={["Query", "Kind", ...SEARCH_MODES.map(([, name]) => name)]}
        rows={queries.map((q) => ({
          key: q.query_id,
          weak: q.modes.hybrid.precision_at_10 === 0,
          cells: [q.query, q.kind, ...SEARCH_MODES.map(([mode]) => q.modes[mode].precision_at_10.toFixed(1))],
        }))}
      />
    </details>
  );
}
