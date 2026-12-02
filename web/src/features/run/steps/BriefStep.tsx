import { plainValue } from "../../../format/formatValues";
import { Facts } from "../../../shared/Facts";
import type { Stage } from "../buildTimeline";

export function BriefStep({ stage }: { stage: Stage }) {
  const { brief, target, position, vms, urgent } = stage.events[0].data;
  return (
    <>
      <p>Queue position {position}{vms ? ", VMS order" : ""}{urgent ? ", urgent" : ""}. Target: {target} qualified people.</p>
      <Facts facts={[
        ["Must have", plainValue(brief.must_have)],
        ["Good to have", plainValue(brief.good_to_have)],
        ["Experience, years", `${plainValue(brief.min_experience_years)} to ${plainValue(brief.max_experience_years)}`],
        ["Location", `${plainValue(brief.city)}, ${plainValue(brief.work_mode)}`],
        ["Budget, LPA", plainValue(brief.budget_max_lpa)],
        ["Notice limit, days", plainValue(brief.effective_notice_limit_days)],
      ]} />
    </>
  );
}
