import type { ExtractionComparison, IngestionSummary, ResumeRow } from "../../data/types/ingestion";
import { useJsonData } from "../../data/useJsonData";
import { labelInSentence } from "../../format/fieldLabels";
import { DataState } from "../../shared/DataState";
import { PageHeader } from "../../shared/PageHeader";
import { Panel } from "../../shared/Panel";
import { DuplicateGroups } from "./DuplicateGroups";
import { ExtractionComparisonView } from "./ExtractionComparisonView";
import { IngestionStages } from "./IngestionStages";
import { ResumeTable } from "./ResumeTable";

export function IngestionPage() {
  const summary = useJsonData<IngestionSummary>("ingestion/summary.json");
  const rows = useJsonData<ResumeRow[]>("ingestion/resumes.json");
  const comparison = useJsonData<ExtractionComparison>("ingestion/extraction_comparison.json");
  return (
    <DataState state={summary} title="Ingestion">
      {(data) => (
        <>
          <PageHeader title="Ingestion" finding={`${data.counts.added} resumes became ${data.people} people: ${data.counts.duplicates} were recognised as someone already stored. ${data.counts.failed} files failed.`} />
          <IngestionStages summary={data} />
          <p className="panel-note">
            The web build re-ran the offline rule pipeline over the committed resumes to record these steps. It used a
            word-hashing embedder, so similarity figures are not shown; extraction and duplicate detection do not depend on it.
          </p>
          <Panel title="Duplicate detection" meta={`${data.duplicates.length} people. Records joined by: ${Object.entries(data.duplicate_reasons).map(([reason, n]) => `${labelInSentence(reason)} ${n}`).join(", ")}`}>
            <DuplicateGroups groups={data.duplicates} />
          </Panel>
          {comparison.status === "ready" && (
            <Panel title="Extraction: offline rules against Claude" meta="Committed traces of a live run">
              <ExtractionComparisonView comparison={comparison.data} />
            </Panel>
          )}
          {rows.status === "ready" && (
            <Panel title="Resumes" meta="Open one to see its text, record and steps">
              <ResumeTable rows={rows.data} />
            </Panel>
          )}
        </>
      )}
    </DataState>
  );
}
