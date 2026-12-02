import { useState } from "react";
import type { IngestionSummary } from "../../data/types/ingestion";
import { label } from "../../format/fieldLabels";
import { hrefFor } from "../../routing/routes";
import { Pill } from "../../shared/Pill";
import { DUPLICATE_FIELDS } from "./profileFields";
import { ProfileTable } from "./ProfileTable";

/** The people registered more than once: pick one to see the records side by side. */
export function DuplicateGroups({ groups }: { groups: IngestionSummary["duplicates"] }) {
  const [selected, setSelected] = useState(groups[0]?.person);
  const group = groups.find((g) => g.person === selected);
  if (!group) return <p className="empty">No resume was recognised as a duplicate.</p>;
  const reasons = [...new Set(group.records.flatMap((r) => r.matched.flatMap((m) => m.reasons)))];
  return (
    <div className="duplicates">
      <ul className="duplicate-list" aria-label="People registered more than once">
        {groups.map((g) => (
          <li key={g.person}>
            <button type="button" aria-pressed={g.person === selected} onClick={() => setSelected(g.person)}>
              <span>{String(g.records[0].profile.name?.value ?? g.person)}</span>
              <span className="mono muted">{g.records.map((r) => r.id.replace("CAND-", "")).join(" + ")}</span>
            </button>
          </li>
        ))}
      </ul>
      <div className="duplicate-detail">
        <p className="duplicate-reasons">Joined because: {reasons.map((r) => <Pill key={r}>{label(r)}</Pill>)}</p>
        <ProfileTable
          caption={`Records of ${group.person}`}
          fields={DUPLICATE_FIELDS}
          columns={group.records.map((r) => ({ key: r.id, profile: r.profile, title: <a className="mono" href={hrefFor("ingestion", r.id)}>{r.file}</a> }))}
        />
      </div>
    </div>
  );
}
