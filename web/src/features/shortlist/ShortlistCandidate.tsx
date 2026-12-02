import type { ShortlistEntry } from "../../data/types/matchingRun";
import { hrefFor } from "../../routing/routes";
import { Checks } from "../../shared/Checks";
import { EvidenceList } from "../../shared/EvidenceList";
import { Pill } from "../../shared/Pill";
import { candidateFacts } from "./candidateFacts";
import { DecisionButtons } from "./DecisionButtons";
import type { Decision } from "./decisionStore";

export function ShortlistCandidate({ entry, decision, onToggle }: { entry: ShortlistEntry; decision: Decision | undefined; onToggle: (decision: Decision) => void }) {
  return (
    <li className={`candidate ${decision ? `candidate-${decision}` : ""}`}>
      <div className="candidate-score">
        <span className="candidate-rank">Rank {entry.rank}</span>
        <span className="candidate-points">{entry.score}</span>
        <Pill tone={entry.qualifies ? "positive" : "neutral"}>{entry.qualifies ? "Qualifies" : "Below the bar"}</Pill>
      </div>
      <div className="candidate-body">
        <h3>
          {entry.headline ?? "No headline"}{" "}
          <a className="mono candidate-id" href={hrefFor("ingestion", entry.candidate_id)}>{entry.candidate_id}</a>
        </h3>
        <p className="muted">
          {candidateFacts(entry)}
          {entry.other_records.length > 0 && ` · also registered as ${entry.other_records.join(", ")}`}
        </p>
        <Checks checks={entry.checks} />
        <div className="candidate-why">
          <div>
            <h4>Reasons</h4>
            <ul>{entry.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>
          </div>
          <div>
            <h4>Gaps</h4>
            {entry.gaps.length ? <ul>{entry.gaps.map((gap) => <li key={gap}>{gap}</li>)}</ul> : <p className="muted">None recorded.</p>}
            {entry.unsupported.length > 0 && (<><h4>Claims without support</h4><ul>{entry.unsupported.map((u) => <li key={u}>{u}</li>)}</ul></>)}
          </div>
        </div>
        <details>
          <summary>Evidence for each must-have</summary>
          <EvidenceList evidence={entry.evidence} />
        </details>
      </div>
      <DecisionButtons candidate={entry.candidate_id} decision={decision} onToggle={onToggle} />
    </li>
  );
}
