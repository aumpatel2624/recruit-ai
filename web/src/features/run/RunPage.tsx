import type { InboxOrder } from "../../data/types/jobOrder";
import type { MatchingRunPage, RunName } from "../../data/types/matchingRun";
import { useJsonData } from "../../data/useJsonData";
import { hrefFor } from "../../routing/routes";
import { DataState } from "../../shared/DataState";
import { OrderPicker } from "../../shared/OrderPicker";
import { OrderScreen } from "../../shared/OrderScreen";
import { PageHeader } from "../../shared/PageHeader";
import { Panel } from "../../shared/Panel";
import { BackendComparison } from "./BackendComparison";
import { buildTimeline } from "./buildTimeline";
import { CandidateFunnel } from "./CandidateFunnel";
import { ReplayControls } from "./ReplayControls";
import { RunTabs } from "./RunTabs";
import { runsFor } from "./runNames";
import { RunTotalsStrip } from "./RunTotalsStrip";
import { summarizeRun } from "./summarizeRun";
import { TimelineStage } from "./TimelineStage";
import { useReplay } from "./useReplay";

export function RunPage({ reference, run }: { reference: string | null; run: RunName }) {
  return (
    <OrderScreen reference={reference} title="Agent run">
      {(order, orders) => {
        const recorded = runsFor(order.has_claude_run).includes(run) ? run : "rules";
        return <RunOfOrder key={`${order.reference}/${recorded}`} order={order} orders={orders} run={recorded} />;
      }}
    </OrderScreen>
  );
}

function RunOfOrder({ order, orders, run }: { order: InboxOrder; orders: InboxOrder[]; run: RunName }) {
  const state = useJsonData<MatchingRunPage>(`runs/${run}/${order.reference}.json`);
  return (
    <DataState state={state} title="Agent run">
      {(page) => <RunReplay page={page} order={order} orders={orders} run={run} />}
    </DataState>
  );
}

function RunReplay({ page, order, orders, run }: { page: MatchingRunPage; order: InboxOrder; orders: InboxOrder[]; run: RunName }) {
  const stages = buildTimeline(page.events);
  const totals = summarizeRun(page);
  const replay = useReplay(stages.length);
  const shortlistHref = hrefFor("shortlist", order.reference, run);
  return (
    <>
      <PageHeader
        title={`Agent run: ${order.title}`}
        finding={`${order.client}. ${totals.qualified} qualified against a target of ${totals.target} after ${totals.rounds} round${totals.rounds === 1 ? "" : "s"}; ${page.result.stop_reason}.`}
        actions={<a className="button button-primary" href={shortlistHref}>Review the shortlist</a>}
      />
      <OrderPicker orders={orders} reference={order.reference} onPick={(next) => (window.location.hash = hrefFor("run", next, run))} />
      <RunTabs reference={order.reference} run={run} hasClaudeRun={order.has_claude_run} />
      <RunTotalsStrip totals={totals} />
      <Panel title="Where each retrieved person ended up" meta="One square per person">
        <CandidateFunnel events={page.events} />
      </Panel>
      {order.has_claude_run && <BackendComparison reference={order.reference} />}
      <Panel title="Replay" meta="Recorded trace; nothing runs in your browser">
        <ReplayControls replay={replay} total={stages.length} />
        <ol className="timeline">
          {stages.slice(0, replay.shown).map((stage, n) => (
            <TimelineStage key={n} stage={stage} shortlist={page.result.shortlist} shortlistHref={shortlistHref} />
          ))}
        </ol>
      </Panel>
    </>
  );
}
