import type { Evidence } from "../data/types/matchingRun";

/** For each must-have skill: how the resume shows it, and the sentence that does. */
export function EvidenceList({ evidence }: { evidence: Record<string, Evidence | string> }) {
  return (
    <dl className="evidence">
      {Object.entries(evidence).map(([skill, found]) => {
        const { how, quote } = typeof found === "string" ? { how: found, quote: "" } : found;
        return (
          <div key={skill}>
            <dt>{skill} <span className="muted">{how}</span></dt>
            {quote && <dd><q>{quote}</q></dd>}
          </div>
        );
      })}
    </dl>
  );
}
