import { duration } from "../../../format/formatValues";
import { eventOf, type Stage } from "../buildTimeline";

export function RetrieveStep({ stage }: { stage: Stage }) {
  const done = eventOf(stage, "retrieve.done");
  return (
    <>
      <ul className="query-results">
        {stage.events.filter((e) => e.step === "retrieve.query").map((e) => (
          <li key={e.seq}>
            <code>{e.data.query}</code>
            <span className="num">{e.data.results} people, {e.data.mode}</span>
          </li>
        ))}
      </ul>
      {done && <p className="muted">Merged into {done.data.retrieved} people, {done.data.new} not seen before, in {duration(done.data.seconds)}.</p>}
    </>
  );
}
