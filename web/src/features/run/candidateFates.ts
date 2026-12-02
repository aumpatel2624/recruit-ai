/** What happened to every person a round retrieved. */
import type { TraceEvent } from "../../data/types/trace";

export type Fate = "shortlisted" | "qualified" | "unqualified" | "no-evidence" | "seen";

export const FATES: { fate: Fate; label: string }[] = [
  { fate: "shortlisted", label: "On the shortlist" },
  { fate: "qualified", label: "Qualified, below the cut" },
  { fate: "unqualified", label: "Scored, not qualified" },
  { fate: "no-evidence", label: "No evidence for a must-have" },
  { fate: "seen", label: "Seen in an earlier round" },
];

export interface RoundPool {
  round: number;
  people: { id: string; fate: Fate; detail: string }[];
}

export function candidateFates(events: TraceEvent[]): RoundPool[] {
  const shortlisted = new Set<string>(
    events.find((e) => e.step === "shortlist.final")?.data.candidates.map((c: { candidate_id: string }) => c.candidate_id) ?? [],
  );
  return events
    .filter((e) => e.step === "retrieve.done")
    .map((retrieval) => {
      const round: number = retrieval.data.round;
      const inRound = (step: string) => events.filter((e) => e.step === step && e.data.round === round);
      const missing = new Map<string, string[]>(
        inRound("evidence.gate").flatMap((e) => e.data.excluded.map((x: { candidate_id: string; missing: string[] }) => [x.candidate_id, x.missing])),
      );
      const scores = new Map(inRound("score.candidate").map((e) => [e.data.candidate_id as string, e.data]));
      const people = (retrieval.data.candidates as string[]).map((id) => {
        const score = scores.get(id);
        if (score) {
          const fate: Fate = shortlisted.has(id) ? "shortlisted" : score.qualifies ? "qualified" : "unqualified";
          return { id, fate, detail: `scored ${score.score}` };
        }
        const lacks = missing.get(id);
        if (lacks) return { id, fate: "no-evidence" as Fate, detail: `no evidence for ${lacks.join(", ")}` };
        return { id, fate: "seen" as Fate, detail: "already handled in an earlier round" };
      });
      const order = FATES.map((f) => f.fate);
      people.sort((a, b) => order.indexOf(a.fate) - order.indexOf(b.fate));
      return { round, people };
    });
}
