import type { EvaluationReport } from "../../data/types/evaluation";
import { useJsonData } from "../../data/useJsonData";
import { percent, sentence } from "../../format/formatValues";
import { DataState } from "../../shared/DataState";
import { PageHeader } from "../../shared/PageHeader";
import { Panel } from "../../shared/Panel";
import { REPOSITORY_URL } from "../../shell/repositoryUrl";
import { Caveats } from "./Caveats";
import { ClaudeResults } from "./ClaudeResults";
import { FailureSummary } from "./FailureSummary";
import { IngestionAccuracy } from "./IngestionAccuracy";
import { MatchingResults } from "./MatchingResults";
import { ParserResults } from "./ParserResults";
import { SearchResults } from "./SearchResults";

export function EvaluationPage() {
  const state = useJsonData<EvaluationReport>("evaluation.json");
  return (
    <DataState state={state} title="Evaluation">
      {(report) => (
        <>
          <PageHeader
            title="Evaluation"
            finding={`On job orders the rules were not written for, the parser reads ${percent(report.parsing.heldout.overall.share)} of stated values and matching recall falls to ${percent(report.matching.heldout_end_to_end.summary.recall_at_20_mean)}.`}
            actions={<a className="button" href={`${REPOSITORY_URL}/blob/main/docs/evaluation.md`}>Full report</a>}
          />
          <p className="panel-note">Run of {report.generated_on}: offline rules, <span className="mono">{report.embedder}</span> embeddings, {report.data.resumes} synthetic resumes, {report.data.synthetic_orders} synthetic and {report.data.heldout_orders} held-out job orders, {report.data.heldout_queries} held-out queries.</p>
          <Panel title="Where it fails, beside where it holds"><FailureSummary report={report} /></Panel>
          <Panel title="What these numbers cannot say"><Caveats /></Panel>
          <Panel title="Job-order matching"><MatchingResults report={report} /></Panel>
          <Panel title="Parser"><ParserResults parsing={report.parsing} /></Panel>
          <Panel title="Search"><SearchResults report={report} /></Panel>
          {report.claude.status === "measured" && <Panel title="Claude backends, live run"><ClaudeResults claude={report.claude} /></Panel>}
          <Panel title="Ingestion"><IngestionAccuracy ingestion={report.ingestion} /></Panel>
          <Panel title="Model cost of the default pipeline">
            <p>{report.usage.calls} model calls, {report.usage.input_tokens + report.usage.output_tokens} tokens, ${report.usage.cost_usd.toFixed(2)}. {sentence(report.usage.note)}</p>
          </Panel>
        </>
      )}
    </DataState>
  );
}
