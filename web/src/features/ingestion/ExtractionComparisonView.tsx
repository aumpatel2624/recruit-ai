import { useState } from "react";
import type { ExtractionComparison } from "../../data/types/ingestion";
import { count, duration, usd } from "../../format/formatValues";
import { StatStrip } from "../../shared/StatStrip";
import { differingFields } from "./profileDifferences";
import { COMPARED_FIELDS } from "./profileFields";
import { ProfileTable } from "./ProfileTable";

/** The same resumes read by the rules and by Claude, from the committed traces. */
export function ExtractionComparisonView({ comparison }: { comparison: ExtractionComparison }) {
  const rows = comparison.resumes.map((r) => ({ ...r, differs: differingFields([r.rules, r.claude], COMPARED_FIELDS).size }));
  const [selected, setSelected] = useState(rows[0].id);
  const resume = rows.find((r) => r.id === selected)!;
  const { usage } = comparison;
  return (
    <>
      <StatStrip
        label="Claude extraction usage"
        stats={[
          { label: "Resumes", value: rows.length, note: "read by both backends" },
          { label: "Model calls", value: usage.calls, note: `${usage.failures} failed, ${usage.fallbacks} fell back` },
          { label: "Tokens", value: count(usage.input_tokens + usage.output_tokens), note: `${count(usage.input_tokens)} in, ${count(usage.output_tokens)} out` },
          { label: "Cost", value: usd(usage.cost_usd), note: "SDK estimate; rules cost $0.00" },
          { label: "Time", value: duration(usage.seconds), note: "all calls" },
        ]}
      />
      <label className="select-row">
        Resume
        <select name="compared-resume" value={selected} onChange={(e) => setSelected(e.target.value)}>
          {rows.map((r) => <option key={r.id} value={r.id}>{r.file} · {r.differs === 0 ? "same values" : r.differs === 1 ? "1 field differs" : `${r.differs} fields differ`}</option>)}
        </select>
      </label>
      {resume.call && (
        <p className="model-call">
          <span className="mono">{resume.call.model}</span>
          <span>{count(resume.call.input_tokens)} tokens in</span>
          <span>{count(resume.call.output_tokens)} out</span>
          <span>{usd(resume.call.cost_usd)}</span>
          <span>{duration(resume.call.seconds)}</span>
        </p>
      )}
      <ProfileTable caption={`${resume.file} read by both backends`} fields={COMPARED_FIELDS} columns={[{ key: "rules", title: "Offline rules", profile: resume.rules }, { key: "claude", title: "Claude", profile: resume.claude }]} />
      <p className="panel-note">A difference is not by itself an error. <a href="#/evaluation">Evaluation</a> scores both against the true profiles: Claude was worse on headline and skills.</p>
    </>
  );
}
