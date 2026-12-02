import { useState } from "react";
import type { ShortlistEntry } from "../../../data/types/matchingRun";
import { duration } from "../../../format/formatValues";
import { eventOf, type Stage } from "../buildTimeline";
import { ScoredCandidate } from "./ScoredCandidate";

const FIRST = 6;

export function ScoreStep({ stage, shortlist }: { stage: Stage; shortlist: ShortlistEntry[] }) {
  const [all, setAll] = useState(false);
  const rank = (id: string) => shortlist.find((s) => s.candidate_id === id)?.rank ?? Number.MAX_SAFE_INTEGER;
  const scores = stage.events.filter((e) => e.step === "score.candidate").map((e) => e.data).sort((a, b) => b.score - a.score || rank(a.candidate_id) - rank(b.candidate_id));
  const done = eventOf(stage, "score.done");
  return (
    <>
      <p>{scores.length ? `${scores.length} scored${done ? ` in ${duration(done.data.seconds)}` : ""}. Highest first.` : "Nobody new to score in this round."}</p>
      <ul className="scored">
        {(all ? scores : scores.slice(0, FIRST)).map((score) => (
          <ScoredCandidate key={score.candidate_id} score={score} entry={shortlist.find((s) => s.candidate_id === score.candidate_id)} />
        ))}
      </ul>
      {scores.length > FIRST && (
        <button type="button" className="button" onClick={() => setAll(!all)}>{all ? `Show the top ${FIRST}` : `Show all ${scores.length}`}</button>
      )}
    </>
  );
}
