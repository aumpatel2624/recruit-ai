import type { ReactNode } from "react";

export interface Stat {
  label: string;
  value: ReactNode;
  note?: ReactNode;
}

/** Headline figures as one divided strip. */
export function StatStrip({ stats, label }: { stats: Stat[]; label: string }) {
  return (
    <dl className="stat-strip" aria-label={label}>
      {stats.map((stat) => (
        <div className="stat" key={stat.label}>
          <dt>{stat.label}</dt>
          <dd className="stat-value">{stat.value}</dd>
          {stat.note && <dd className="stat-note">{stat.note}</dd>}
        </div>
      ))}
    </dl>
  );
}
