import { label } from "../../../format/fieldLabels";
import { duration } from "../../../format/formatValues";
import { eventOf, type Stage } from "../buildTimeline";

export function OutcomeStep({ stage, shortlistHref }: { stage: Stage; shortlistHref: string }) {
  const stop = eventOf(stage, "loop.stop");
  const final = eventOf(stage, "shortlist.final");
  const end = eventOf(stage, "order.end");
  return (
    <>
      {stop && <p>The loop stopped after {stop.data.rounds} round{stop.data.rounds === 1 ? "" : "s"}: {stop.data.reason}.</p>}
      {final && (
        <p>
          {label(final.data.status)}: {final.data.candidates.length} on the shortlist, {final.data.qualified} qualified.{" "}
          <a href={shortlistHref}>Review the shortlist</a>
        </p>
      )}
      {end && <p className="muted">The whole order took {duration(end.data.seconds)}.</p>}
    </>
  );
}
