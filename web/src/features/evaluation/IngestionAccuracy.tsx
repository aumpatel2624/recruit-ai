import type { EvaluationReport } from "../../data/types/evaluation";
import { label } from "../../format/fieldLabels";
import { ratio } from "../../format/formatValues";
import { DataTable } from "./DataTable";

const DUPLICATE_SIGNALS: Record<string, string> = {
  stored: "All signals, as stored",
  "contact only": "Shared email or phone only",
  "identical text only": "Identical text only",
  "fuzzy only": "Name with history or education only",
  "compatible name only": "Compatible name only (not used)",
};

export function IngestionAccuracy({ ingestion }: { ingestion: EvaluationReport["ingestion"] }) {
  return (
    <>
      <DataTable
        caption="Rule extraction against the true profiles"
        head={["Field", "Correct", "Correct on messy records", "Invented"]}
        rows={Object.entries(ingestion.extraction).map(([name, a]) => ({
          key: name,
          weak: a.correct < a.total,
          cells: [label(name), ratio(a.correct, a.total), ratio(a.messy_correct, a.messy_total), a.invented],
        }))}
      />
      <DataTable
        caption="Duplicate detection over pairs of records"
        head={["Signal", "Pairs found", "Correct", "Precision", "Recall"]}
        rows={Object.entries(ingestion.duplicates).map(([signal, p]) => ({
          key: signal,
          weak: p.recall < 0.5,
          cells: [DUPLICATE_SIGNALS[signal] ?? label(signal), p.predicted, p.correct, p.predicted ? p.precision.toFixed(3) : "–", p.recall.toFixed(3)],
        }))}
      />
      <p className="panel-note">There is no held-out resume set. These scores show that the rules cover these generated layouts, and say nothing about real resumes.</p>
    </>
  );
}
