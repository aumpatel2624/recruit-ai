import type { ShortlistEntry } from "../../data/types/matchingRun";

/** The two shortlists by rank; a person on only one of them is marked. */
export function RankComparison({ rules, claude }: { rules: ShortlistEntry[]; claude: ShortlistEntry[] }) {
  const ranks = Array.from({ length: Math.min(10, Math.max(rules.length, claude.length)) }, (_, n) => n);
  const cell = (entry: ShortlistEntry | undefined, other: ShortlistEntry[]) => {
    if (!entry) return <td className="muted">–</td>;
    const alone = !other.slice(0, 10).some((o) => o.candidate_id === entry.candidate_id);
    return (
      <td className={alone ? "only-here" : ""}>
        <span className="mono">{entry.candidate_id}</span> <span className="num">{entry.score}</span>
        {alone && <span className="visually-hidden"> only on this list</span>}
      </td>
    );
  };
  return (
    <div className="table-scroll">
      <table className="table">
        <caption>Top ten with scores. Shaded: on one list only.</caption>
        <thead><tr><th scope="col" className="num">Rank</th><th scope="col">Rules</th><th scope="col">Claude</th></tr></thead>
        <tbody>
          {ranks.map((n) => (
            <tr key={n}><td className="num">{n + 1}</td>{cell(rules[n], claude)}{cell(claude[n], rules)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
