import type { TraceEvent } from "../../data/types/trace";
import { candidateFates, FATES } from "./candidateFates";

/** One square per person retrieved, shaded by how far that person got. */
export function CandidateFunnel({ events }: { events: TraceEvent[] }) {
  const rounds = candidateFates(events);
  const present = FATES.filter((f) => rounds.some((r) => r.people.some((p) => p.fate === f.fate)));
  return (
    <div className="funnel">
      <ul className="funnel-key">
        {present.map((f) => (
          <li key={f.fate}><span className={`unit unit-${f.fate}`} aria-hidden="true" />{f.label}</li>
        ))}
      </ul>
      {rounds.map(({ round, people }) => {
        const counts = present.map((f) => ({ ...f, n: people.filter((p) => p.fate === f.fate).length })).filter((f) => f.n);
        return (
          <div className="funnel-round" key={round}>
            <p><strong>Round {round}</strong> · {people.length} retrieved</p>
            <div className="units" role="img" aria-label={`Round ${round}: ${counts.map((c) => `${c.n} ${c.label.toLowerCase()}`).join(", ")}`}>
              {people.map((p) => (
                <span key={p.id} className={`unit unit-${p.fate}`} title={`${p.id}: ${p.detail}`} />
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}
