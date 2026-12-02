import { useState } from "react";
import type { EvaluationReport } from "../../data/types/evaluation";
import { percent, ratio } from "../../format/formatValues";
import { FilterChips } from "../../shared/FilterChips";
import { ShareBar } from "../../shared/ShareBar";
import { DataTable } from "./DataTable";
import { QueryTable } from "./QueryTable";
import { differenceName, QUERY_GROUPS, SEARCH_MODES } from "./searchModes";

export function SearchResults({ report }: { report: EvaluationReport }) {
  const [group, setGroup] = useState<(typeof QUERY_GROUPS)[number][0]>("all");
  const shown = report.queries.summary[group];
  const skillNames = report.ingestion.retrieval;
  return (
    <>
      <FilterChips label="Held-out queries" selected={group} onSelect={setGroup} options={QUERY_GROUPS.map(([key, name]) => ({ key, label: name, count: report.queries.summary[key].queries }))} />
      <DataTable
        caption={`Hand-written queries, no filters. A random record is relevant ${percent(shown.chance)} of the time.`}
        textColumns={[1]}
        head={["Mode", "Precision@10", "Capped recall@20", "Mean reciprocal rank", "Nothing relevant in top 10"]}
        rows={SEARCH_MODES.map(([mode, name]) => {
          const s = shown.modes[mode];
          return {
            key: mode,
            weak: mode === "keyword" && group !== "vague",
            cells: [name, <ShareBar share={s.precision_at_10} text={s.precision_at_10.toFixed(3)} weak={mode === "keyword" && group !== "vague"} />, s.capped_recall_at_20.toFixed(3), s.reciprocal_rank.toFixed(3), ratio(s.nothing_relevant_in_top_10, shown.queries)],
          };
        })}
      />
      <DataTable
        caption="Are the differences in precision@10 real? 95% bootstrap intervals"
        textColumns={[3]}
        head={["Comparison", "Difference", "Interval", "Reading"]}
        rows={Object.entries(shown.differences).map(([key, d]) => ({
          key,
          cells: [differenceName(key), d.difference.toFixed(3), `${d.low.toFixed(3)} to ${d.high.toFixed(3)}`, d.low > 0 || d.high < 0 ? "interval excludes zero" : "could be chance"],
        }))}
      />
      <p className="panel-note">
        The other way round on queries made of skill names: keywords {skillNames.keyword.toFixed(3)}, hybrid {skillNames.hybrid.toFixed(3)}, embeddings {skillNames.semantic.toFixed(3)} (precision@10, synthetic orders).
      </p>
      <QueryTable queries={report.queries.queries} />
    </>
  );
}
