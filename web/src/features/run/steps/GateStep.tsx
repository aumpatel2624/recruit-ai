import type { Stage } from "../buildTimeline";

export function GateStep({ stage }: { stage: Stage }) {
  const gate = stage.events[0].data;
  return (
    <>
      <p>Only people with evidence for every must-have skill are scored: {gate.passed} of {gate.checked} passed.</p>
      {gate.excluded.length > 0 && (
        <details>
          <summary>{gate.excluded.length} left out, and the skill each lacks</summary>
          <ul className="excluded">
            {gate.excluded.map((x: { candidate_id: string; missing: string[] }) => (
              <li key={x.candidate_id}><span className="mono">{x.candidate_id}</span> {x.missing.join(", ")}</li>
            ))}
          </ul>
        </details>
      )}
    </>
  );
}
