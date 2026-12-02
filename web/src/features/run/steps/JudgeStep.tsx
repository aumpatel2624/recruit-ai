import { label } from "../../../format/fieldLabels";
import type { Stage } from "../buildTimeline";

export function JudgeStep({ stage }: { stage: Stage }) {
  const judged = stage.events[0].data;
  const failed = Object.entries(judged.failed_checks as Record<string, number>).filter(([, n]) => n > 0);
  return (
    <>
      <p>
        <strong>{judged.qualified} qualified</strong> against a target of {judged.target}: {judged.good ? "enough." : "not enough."}{" "}
        {judged.newly_qualified} newly qualified in this round; {judged.without_evidence} retrieved people lacked evidence.
      </p>
      {failed.length > 0 && <p className="muted">Failed checks: {failed.map(([name, n]) => `${label(name).toLowerCase()} ${n}`).join(", ")}.</p>}
    </>
  );
}
