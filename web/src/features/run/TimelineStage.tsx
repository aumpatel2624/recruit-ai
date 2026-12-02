import type { ShortlistEntry } from "../../data/types/matchingRun";
import { ExternalSearchStrings } from "../../shared/ExternalSearchStrings";
import type { Stage } from "./buildTimeline";
import { ModelCallNote } from "./ModelCallNote";
import { stageTitle } from "./stageTitles";
import { BriefStep } from "./steps/BriefStep";
import { GateStep } from "./steps/GateStep";
import { JudgeStep } from "./steps/JudgeStep";
import { OutcomeStep } from "./steps/OutcomeStep";
import { PlanStep } from "./steps/PlanStep";
import { RetrieveStep } from "./steps/RetrieveStep";
import { ScoreStep } from "./steps/ScoreStep";

function StageBody({ stage, shortlist, shortlistHref }: { stage: Stage; shortlist: ShortlistEntry[]; shortlistHref: string }) {
  switch (stage.kind) {
    case "brief":
      return <BriefStep stage={stage} />;
    case "plan":
      return <PlanStep stage={stage} />;
    case "retrieve":
      return <RetrieveStep stage={stage} />;
    case "gate":
      return <GateStep stage={stage} />;
    case "score":
      return <ScoreStep stage={stage} shortlist={shortlist} />;
    case "judge":
      return <JudgeStep stage={stage} />;
    case "retry":
      return <p>{stage.events[0].data.reason}.</p>;
    case "external":
      return <ExternalSearchStrings search={stage.events[0].data as never} />;
    case "outcome":
      return <OutcomeStep stage={stage} shortlistHref={shortlistHref} />;
  }
}

export function TimelineStage(props: { stage: Stage; shortlist: ShortlistEntry[]; shortlistHref: string }) {
  const { stage } = props;
  return (
    <li className={`stage stage-${stage.kind}`}>
      <p className="stage-round">{stage.round ? `Round ${stage.round}` : ""}</p>
      <div className="stage-body">
        <h3>{stageTitle(stage)}</h3>
        <ModelCallNote calls={stage.calls} />
        <StageBody {...props} />
      </div>
    </li>
  );
}
