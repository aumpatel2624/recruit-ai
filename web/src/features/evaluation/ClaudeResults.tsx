import type { EvaluationReport } from "../../data/types/evaluation";
import { label } from "../../format/fieldLabels";
import { count, plainValue, ratio, usd } from "../../format/formatValues";
import { hrefFor } from "../../routing/routes";
import { DataTable } from "./DataTable";

export function ClaudeResults({ claude }: { claude: EvaluationReport["claude"] }) {
  const { extraction, usage } = claude;
  const wrong = extraction.disagreements.filter((d) => !d.claude_right);
  return (
    <>
      <p className="panel-note">
        One live run on {claude.measured_on}. Matching with <span className="mono">{claude.model}</span>: {claude.comparison.length} orders, {usage.calls} calls,{" "}
        {count(usage.input_tokens)} input and {count(usage.output_tokens)} output tokens, {usd(usage.cost_usd)}. Extraction with <span className="mono">{extraction.model}</span>:{" "}
        {extraction.resumes} resumes, {extraction.usage.calls} calls, {usd(extraction.usage.cost_usd)}. Costs are the SDK's estimate, not a bill.
      </p>
      <DataTable
        caption={`Extraction, correct of resumes that state the value (${extraction.resumes} resumes)`}
        head={["Field", "Claude", "Offline rules"]}
        rows={Object.entries(extraction.fields).map(([name, f]) => ({
          key: name,
          weak: f.claude.correct < f.rules.correct,
          cells: [label(name), ratio(f.claude.correct, f.claude.total), ratio(f.rules.correct, f.rules.total)],
        }))}
      />
      <details>
        <summary>All {wrong.length} values Claude got wrong</summary>
        <DataTable
          caption="Claude's wrong values beside the true value"
          textColumns={[1, 2, 3]}
          head={["Resume", "Field", "True value", "Claude read"]}
          rows={wrong.map((d) => ({
            key: `${d.candidate_id}/${d.field}`,
            cells: [<a className="mono" href={hrefFor("ingestion", d.candidate_id)}>{d.candidate_id}</a>, label(d.field), plainValue(d.truth), plainValue(d.claude)],
          }))}
        />
      </details>
      <DataTable
        caption={`Matching on the same ${claude.comparison.length} orders: shortlist rows that are truly strong`}
        head={["Order", "Truly strong people", "Rules: strong of shown", "Claude: strong of shown", "Rules: scored", "Claude: scored", "Shared in top 10"]}
        rows={claude.comparison.map((c) => ({
          key: c.client_ref,
          cells: [<a href={hrefFor("run", c.client_ref, "claude")}>{c.title} <span className="mono">{c.client_ref}</span></a>, c.claude.strong_people, ratio(c.rules.shortlist_strong, c.rules.shortlist_rows), ratio(c.claude.shortlist_strong, c.claude.shortlist_rows), c.rules.scored, c.claude.scored, c.top10_shared],
        }))}
      />
      <p className="panel-note">
        Both put {claude.summary.shortlist_strong} and {claude.rules_on_the_same_orders.summary.shortlist_strong} truly strong rows in their top 10. Claude's lists are shorter because its search plans filtered harder, so
        its higher share of strong rows does not mean it found more strong people. Every order met its target in round 1, so retries and external search strings have not run against the real model.
      </p>
    </>
  );
}
