import type { EvaluationReport } from "../../data/types/evaluation";

/** What the evaluation's true labels say about the two lists. */
export function TruthNote({ judged }: { judged: EvaluationReport["claude"]["comparison"][number] }) {
  const { claude, rules } = judged;
  return (
    <p className="panel-note">
      Against the evaluation's labels, this order has {claude.strong_people} truly strong people. Strong rows in each top ten:
      rules {rules.shortlist_strong} of {rules.shortlist_rows}, Claude {claude.shortlist_strong} of {claude.shortlist_rows}.
      A shorter list with a higher share of strong rows is not the same as finding more strong people.{" "}
      <a href="#/evaluation">All evaluation results</a>
    </p>
  );
}
