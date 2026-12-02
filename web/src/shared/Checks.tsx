import type { CheckVerdict } from "../data/types/matchingRun";
import { label } from "../format/fieldLabels";
import { Pill, type Tone } from "./Pill";

const TONE: Record<string, Tone> = { pass: "positive", near: "warning", fail: "negative", unknown: "neutral" };

/** The requirement checks of a candidate; the verdict is written, not only coloured. */
export function Checks({ checks }: { checks: Record<string, CheckVerdict> }) {
  return (
    <ul className="checks">
      {Object.entries(checks).map(([name, verdict]) => (
        <li key={name}><Pill tone={TONE[verdict] ?? "neutral"}>{label(name)}: {verdict}</Pill></li>
      ))}
    </ul>
  );
}
