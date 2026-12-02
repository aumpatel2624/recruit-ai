import type { ReactNode } from "react";
import type { CandidateProfile } from "../../data/types/ingestion";
import { label } from "../../format/fieldLabels";
import { plainValue } from "../../format/formatValues";
import { differingFields } from "./profileDifferences";

/** Profiles side by side, one column each; rows that disagree are shaded and named. */
export function ProfileTable({ columns, fields, caption }: {
  columns: { title: ReactNode; key: string; profile: CandidateProfile }[];
  fields: string[];
  caption: string;
}) {
  const differs = differingFields(columns.map((c) => c.profile), fields);
  return (
    <div className="table-scroll" tabIndex={0} role="region" aria-label={caption}>
      <table className="table profile-table">
        <caption className="visually-hidden">{caption}</caption>
        <thead>
          <tr><th scope="col">Field</th>{columns.map((c) => <th scope="col" key={c.key}>{c.title}</th>)}</tr>
        </thead>
        <tbody>
          {fields.map((name) => (
            <tr key={name} className={differs.has(name) ? "differs" : ""}>
              <th scope="row">{label(name)}{differs.has(name) && <span className="differs-mark">differs</span>}</th>
              {columns.map((c) => <td key={c.key}>{plainValue(c.profile[name]?.value)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
