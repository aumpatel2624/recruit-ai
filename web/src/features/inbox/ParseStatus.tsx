import type { InboxOrder } from "../../data/types/jobOrder";

/** How many of the record's fields the parser found; the rest the source did not yield. */
export function ParseStatus({ fields }: { fields: InboxOrder["fields"] }) {
  const total = fields.parsed + fields.not_found;
  return (
    <span className="parse-status">
      <span className="field-ticks" aria-hidden="true">
        {Array.from({ length: total }, (_, n) => (
          <span key={n} className={n < fields.parsed ? "tick" : "tick tick-missing"} />
        ))}
      </span>
      <span>
        {fields.parsed} of {total} fields
      </span>
    </span>
  );
}
