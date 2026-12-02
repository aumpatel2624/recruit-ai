import type { MatchOutcome } from "../../data/types/jobOrder";
import { Pill } from "../../shared/Pill";

/** What the committed matching run left for the recruiter. */
export function MatchStatus({ match }: { match: MatchOutcome | null }) {
  if (!match) return <Pill>Not matched</Pill>;
  if (match.thin) return <Pill tone="warning">Thin: {match.qualified} of {match.target}</Pill>;
  return <Pill tone="positive">{match.shortlisted} to review</Pill>;
}
