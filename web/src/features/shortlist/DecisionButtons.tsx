import type { Decision } from "./decisionStore";

export function DecisionButtons({ candidate, decision, onToggle }: { candidate: string; decision: Decision | undefined; onToggle: (decision: Decision) => void }) {
  return (
    <div className="decision" role="group" aria-label={`Decision on ${candidate}`}>
      <button type="button" className="button decision-accept" aria-pressed={decision === "accept"} onClick={() => onToggle("accept")}>
        {decision === "accept" ? "Accepted" : "Accept"}
      </button>
      <button type="button" className="button decision-reject" aria-pressed={decision === "reject"} onClick={() => onToggle("reject")}>
        {decision === "reject" ? "Rejected" : "Reject"}
      </button>
    </div>
  );
}
