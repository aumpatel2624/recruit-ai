import type { ResumePage } from "../../data/types/ingestion";
import { useJsonData } from "../../data/useJsonData";
import { label, originText } from "../../format/fieldLabels";
import { plainValue } from "../../format/formatValues";
import { DataState } from "../../shared/DataState";
import { PageHeader } from "../../shared/PageHeader";
import { Panel } from "../../shared/Panel";
import { Pill } from "../../shared/Pill";
import { TraceSteps } from "../../shared/TraceSteps";

export function ResumePageView({ id }: { id: string }) {
  const state = useJsonData<ResumePage>(`ingestion/resumes/${id}.json`);
  return (
    <DataState state={state} title={`Resume ${id}`}>
      {(resume) => (
        <>
          <PageHeader
            title={`Resume ${resume.id}`}
            finding={resume.person === resume.id ? "Stored as its own person." : `Recognised as the same person as ${resume.person}.`}
            actions={<a className="button" href="#/ingestion">All resumes</a>}
          />
          {resume.warnings.map((w) => <p className="notice" key={w}>{w}</p>)}
          <div className="parser-columns">
            <Panel title="Text read from the file" meta={<span className="mono">{resume.file}</span>}>
              <div className="source"><figure className="source-block"><pre tabIndex={0}>{resume.text}</pre></figure></div>
            </Panel>
            <Panel title="Extracted profile" meta="Fixed rules; all contact details are invented">
              <ul className="record">
                {Object.entries(resume.profile).map(([name, field]) => (
                  <li key={name} className="record-row">
                    <span className="record-name">{label(name)}</span>
                    <span className="record-value">{plainValue(field.value)}</span>
                    <span className="record-status">{field.status === "not_found" ? <Pill tone="warning">Not found</Pill> : <Pill tone="positive">Parsed</Pill>}</span>
                    {field.origin && <span className="record-origin">{originText(field.origin)}</span>}
                  </li>
                ))}
              </ul>
            </Panel>
          </div>
          <Panel title="Ingestion steps" meta={`${resume.steps.length} trace events`}>
            <TraceSteps steps={resume.steps} />
          </Panel>
        </>
      )}
    </DataState>
  );
}
