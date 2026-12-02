import type { TypedField } from "../../data/types/trace";
import { label, originText } from "../../format/fieldLabels";
import { plainValue } from "../../format/formatValues";
import { Pill } from "../../shared/Pill";

/** The structured record: every field with its value, whether it was found, and from where. */
export function ParsedRecord({ fields, selected, onSelect }: { fields: Record<string, TypedField>; selected: string | null; onSelect: (name: string | null) => void }) {
  return (
    <ul className="record">
      {Object.entries(fields).map(([name, field]) => {
        const found = field.status !== "not_found";
        return (
          <li key={name}>
            <button type="button" className="record-row" aria-pressed={selected === name} disabled={!found} onClick={() => onSelect(selected === name ? null : name)}>
              <span className="record-name">{label(name)}</span>
              <span className="record-value">{plainValue(field.value)}</span>
              <span className="record-status">
                {found ? <Pill tone="positive">Parsed</Pill> : <Pill tone="warning">Not found</Pill>}
              </span>
              {field.origin && <span className="record-origin">{originText(field.origin)}</span>}
            </button>
          </li>
        );
      })}
    </ul>
  );
}
