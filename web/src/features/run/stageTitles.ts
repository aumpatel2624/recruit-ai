import { eventOf, type Stage } from "./buildTimeline";

/** The heading of a stage, carrying its count so a collapsed view still reads. */
export function stageTitle(stage: Stage): string {
  const data = stage.events[0].data;
  switch (stage.kind) {
    case "brief":
      return `Brief: ${data.brief.title}`;
    case "plan":
      return `Search plan: ${data.queries.length} ${data.queries.length === 1 ? "query" : "queries"}`;
    case "retrieve":
      return `Retrieved ${eventOf(stage, "retrieve.done")?.data.retrieved ?? "?"} people`;
    case "gate":
      return `Evidence gate: ${data.passed} of ${data.checked} pass`;
    case "score":
      return `Scored ${stage.events.filter((e) => e.step === "score.candidate").length} candidates`;
    case "judge":
      return `Quality check: ${data.qualified} of ${data.target} qualified`;
    case "retry":
      return "Retry: rewrite the search";
    case "external":
      return "External search strings";
    case "outcome":
      return "Outcome";
  }
}
