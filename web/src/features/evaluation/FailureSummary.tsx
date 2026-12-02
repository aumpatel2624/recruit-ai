import type { EvaluationReport } from "../../data/types/evaluation";
import { ShareBar } from "../../shared/ShareBar";
import { headToHead, type Measure } from "./headToHead";

function Row({ measure, weak }: { measure: Measure; weak: boolean }) {
  return (
    <div className="versus-row">
      <span>{measure.what}</span>
      <ShareBar share={measure.share} text={measure.text} weak={weak} />
    </div>
  );
}

export function FailureSummary({ report }: { report: EvaluationReport }) {
  return (
    <ul className="versus">
      {headToHead(report).map((pair) => (
        <li key={pair.title}>
          <h3>{pair.title}</h3>
          <Row measure={pair.weak} weak />
          <Row measure={pair.strong} weak={false} />
          <p className="muted">{pair.why}</p>
        </li>
      ))}
    </ul>
  );
}
