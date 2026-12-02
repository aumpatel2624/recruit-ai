import type { EvaluationReport, MatchingSet } from "../../data/types/evaluation";
import { duration, percent, ratio } from "../../format/formatValues";
import { label } from "../../format/fieldLabels";
import { DataTable } from "./DataTable";
import { SEARCH_MODES } from "./searchModes";

const SETS: [keyof EvaluationReport["matching"], string, boolean][] = [
  ["synthetic", "Synthetic orders", false],
  ["heldout_end_to_end", "Held-out, parsed by the pipeline", true],
  ["heldout_true_requirements", "Held-out, requirements typed in", false],
];

function cells(name: string, { summary: s, loop }: MatchingSet) {
  return [
    name,
    s.orders,
    percent(s.recall_at_20_mean),
    ratio(s.first_strong_missing, s.orders_with_a_strong_person),
    ratio(s.shortlist_strong, s.shortlist_rows),
    ratio(s.shortlist_strong, s.shortlist_strong_possible),
    ratio(s.shortlist_fit, s.shortlist_rows),
    `${loop.retries} on ${loop.orders_retried} of ${loop.ran}`,
    duration(loop.seconds.p50),
  ];
}

export function MatchingResults({ report }: { report: EvaluationReport }) {
  const baselines = report.matching.synthetic.search_baselines ?? {};
  return (
    <>
      <DataTable
        caption="Matching loop on each order set"
        head={["Order set", "Orders", "Recall@20", "No strong person in top 20", "Top-10 rows strong", "Strong found of those that fit", "Top-10 strong or partial", "Retries", "Time, p50"]}
        rows={SETS.map(([key, name, weak]) => ({ key, weak, cells: cells(name, report.matching[key]) }))}
      />
      <DataTable
        caption="Synthetic orders: the loop against one search of title and skills"
        head={["Ranking", "Recall@20", "Top-10 rows strong"]}
        rows={[
          ["Matching loop", report.matching.synthetic.summary],
          ...SEARCH_MODES.filter(([mode]) => baselines[mode]).map(([mode, modeName]) => [`One search: ${modeName.toLowerCase()}`, baselines[mode]]),
        ].map(([name, s]) => {
          const summary = s as MatchingSet["summary"];
          return { key: name as string, cells: [name as string, percent(summary.recall_at_20_mean), ratio(summary.shortlist_strong, summary.shortlist_rows)] };
        })}
      />
      <details>
        <summary>Every held-out order, as the pipeline parsed it</summary>
        <DataTable
          caption="Held-out orders end to end"
          textColumns={[1, 2, 3]}
          head={["Order", "Title", "Writing style", "Outcome", "Strong people", "Found in top 20"]}
          rows={report.matching.heldout_end_to_end.orders.map((o) => ({
            key: o.client_ref,
            weak: o.status !== "matched" || (o.strong_people > 0 && o.strong_found === 0),
            cells: [o.client_ref, o.title, label(o.style ?? ""), label(o.status), o.strong_people, o.strong_found],
          }))}
        />
      </details>
    </>
  );
}
