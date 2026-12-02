import type { IngestionSummary } from "../../data/types/ingestion";
import { count } from "../../format/formatValues";

const STAGES: [string, string, string][] = [
  ["source.open", "Opened", "resume files"],
  ["text.extract", "Text read", "PDF, DOCX, TXT"],
  ["extract.profile", "Profiles", "structured by fixed rules"],
  ["pii.redact", "Redacted", "contact details removed"],
  ["dedup.match", "Duplicates", "joined to an earlier person"],
  ["index.save", "Saved", "to the candidate database"],
];

/** Each ingestion step with the number of resumes that passed through it. */
export function IngestionStages({ summary }: { summary: IngestionSummary }) {
  return (
    <ol className="ingest-stages">
      {STAGES.map(([step, name, note]) => (
        <li key={step}>
          <span className="ingest-count">{count(summary.steps[step] ?? 0)}</span>
          <span className="ingest-name">{name}</span>
          <span className="muted">{note}</span>
        </li>
      ))}
    </ol>
  );
}
