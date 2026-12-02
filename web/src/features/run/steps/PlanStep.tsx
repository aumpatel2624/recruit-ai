import { tracedText } from "../../../format/tracedText";
import { Facts } from "../../../shared/Facts";
import type { Stage } from "../buildTimeline";
import { filterSummary } from "../filterSummary";

/** The pipeline keeps this many characters of a model's rationale. */
const RATIONALE_CAP = 500;

export function PlanStep({ stage }: { stage: Stage }) {
  const plan = stage.events[0].data;
  return (
    <>
      <p className="rationale">{tracedText(plan.rationale, RATIONALE_CAP)}</p>
      <h4>Queries</h4>
      <ul className="queries">
        {plan.queries.map((query: string) => <li key={query}><code>{query}</code></li>)}
      </ul>
      <h4>Filters</h4>
      <Facts facts={filterSummary(plan.filters)} />
      <p className="muted">Written by {plan.written_by}.</p>
    </>
  );
}
