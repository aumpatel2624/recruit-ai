import { useMemo, useSyncExternalStore } from "react";
import { decisionStore, parseDecisions, type Decision } from "./decisionStore";

/** The decisions for the candidates of one shortlist. */
export function useRecruiterDecisions(scope: string, candidates: string[]) {
  const stored = useSyncExternalStore(decisionStore.subscribe, decisionStore.read);
  const all = useMemo(() => parseDecisions(stored), [stored]);
  const keyOf = (candidate: string) => `${scope}/${candidate}`;
  const decisionOf = (candidate: string): Decision | undefined => all[keyOf(candidate)];
  const counts = {
    accepted: candidates.filter((c) => decisionOf(c) === "accept").length,
    rejected: candidates.filter((c) => decisionOf(c) === "reject").length,
  };
  return {
    decisionOf,
    counts: { ...counts, open: candidates.length - counts.accepted - counts.rejected },
    toggle: (candidate: string, decision: Decision) => decisionStore.toggle(keyOf(candidate), decision),
    clear: () => decisionStore.clear(candidates.map(keyOf)),
  };
}
