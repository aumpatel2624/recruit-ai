/** Group the flat trace of one job order into the stages of its query, score and retry loop. */
import type { TraceEvent } from "../../data/types/trace";

export type StageKind = "brief" | "plan" | "retrieve" | "gate" | "score" | "judge" | "retry" | "external" | "outcome";

export interface Stage {
  kind: StageKind;
  round: number | null;
  events: TraceEvent[];
  /** Model calls made for this stage; empty under the offline rules. */
  calls: TraceEvent[];
}

const STAGE_OF_STEP: Record<string, StageKind> = {
  "order.start": "brief",
  "plan.write": "plan",
  "retrieve.query": "retrieve",
  "retrieve.done": "retrieve",
  "evidence.gate": "gate",
  "score.candidate": "score",
  "score.done": "score",
  "quality.judge": "judge",
  "loop.retry": "retry",
  "external.queries": "external",
  "loop.stop": "outcome",
  "shortlist.final": "outcome",
  "order.end": "outcome",
};

export function buildTimeline(events: TraceEvent[]): Stage[] {
  const stages: Stage[] = [];
  let calls: TraceEvent[] = [];
  let round: number | null = null;
  for (const event of events) {
    if (event.step === "llm.call") {
      calls.push(event); // a call is traced before the stage its answer feeds
      continue;
    }
    // Steps this screen does not know, such as warnings, join the stage they happened in.
    const kind = STAGE_OF_STEP[event.step] ?? stages.at(-1)?.kind ?? "brief";
    if (typeof event.data.round === "number") round = event.data.round;
    const stageRound = kind === "brief" || kind === "outcome" || kind === "external" ? null : round;
    const last = stages.at(-1);
    if (last && last.kind === kind && last.round === stageRound) {
      last.events.push(event);
      last.calls.push(...calls);
    } else {
      stages.push({ kind, round: stageRound, events: [event], calls });
    }
    calls = [];
  }
  if (calls.length) stages.at(-1)?.calls.push(...calls);
  return stages;
}

export function eventOf(stage: Stage, step: string): TraceEvent | undefined {
  return stage.events.find((e) => e.step === step);
}
