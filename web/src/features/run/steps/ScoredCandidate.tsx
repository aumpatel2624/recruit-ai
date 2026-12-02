import type { ShortlistEntry } from "../../../data/types/matchingRun";
import { Checks } from "../../../shared/Checks";
import { EvidenceList } from "../../../shared/EvidenceList";
import { Pill } from "../../../shared/Pill";

/** One scored person; opening the row shows the evidence and the reasons. */
export function ScoredCandidate({ score, entry }: { score: Record<string, any>; entry: ShortlistEntry | undefined }) {
  return (
    <li>
      <details>
        <summary>
          <span className="mono">{score.candidate_id}</span>
          <span className="score num">{score.score}</span>
          <Pill tone={score.qualifies ? "positive" : "neutral"}>{score.qualifies ? "Qualifies" : "Does not qualify"}</Pill>
          <span className="muted">{entry ? `${entry.headline ?? "no headline"} · rank ${entry.rank}` : "not on the shortlist"}</span>
        </summary>
        <div className="scored-detail">
          <Checks checks={score.checks} />
          <EvidenceList evidence={entry?.evidence ?? score.evidence} />
          <h5>Reasons</h5>
          <ul>{score.reasons.map((r: string) => <li key={r}>{r}</li>)}</ul>
          {score.gaps.length > 0 && (<><h5>Gaps</h5><ul>{score.gaps.map((g: string) => <li key={g}>{g}</li>)}</ul></>)}
          {score.unsupported.length > 0 && (<><h5>Claims without support</h5><ul>{score.unsupported.map((u: string) => <li key={u}>{u}</li>)}</ul></>)}
          <p className="muted">Scored by {score.scored_by}.</p>
        </div>
      </details>
    </li>
  );
}
