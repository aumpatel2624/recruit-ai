import type { TraceEvent } from "../data/types/trace";

/** What a pipeline stage did to one file, in the order it traced it. */
export function TraceSteps({ steps }: { steps: TraceEvent[] }) {
  return (
    <ol className="step-list">
      {steps.map((step) => (
        <li key={step.seq} className={step.level === "info" ? "" : "step-warning"}>
          <code>{step.step}</code>
          <span>{step.message}</span>
        </li>
      ))}
    </ol>
  );
}
