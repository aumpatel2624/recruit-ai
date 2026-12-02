import type { InboxOrder } from "../../data/types/jobOrder";
import type { MatchingRunPage, RunName } from "../../data/types/matchingRun";
import { useJsonData } from "../../data/useJsonData";
import { hrefFor } from "../../routing/routes";
import { DataState } from "../../shared/DataState";
import { ExternalSearchStrings } from "../../shared/ExternalSearchStrings";
import { OrderPicker } from "../../shared/OrderPicker";
import { OrderScreen } from "../../shared/OrderScreen";
import { PageHeader } from "../../shared/PageHeader";
import { Panel } from "../../shared/Panel";
import { runsFor } from "../run/runNames";
import { RunTabs } from "../run/RunTabs";
import { ShortlistCandidate } from "./ShortlistCandidate";
import { useRecruiterDecisions } from "./useRecruiterDecisions";

export function ShortlistPage({ reference, run }: { reference: string | null; run: RunName }) {
  return (
    <OrderScreen reference={reference} title="Shortlist">
      {(order, orders) => {
        const recorded = runsFor(order.has_claude_run).includes(run) ? run : "rules";
        return <ShortlistOfOrder key={`${order.reference}/${recorded}`} order={order} orders={orders} run={recorded} />;
      }}
    </OrderScreen>
  );
}

function ShortlistOfOrder({ order, orders, run }: { order: InboxOrder; orders: InboxOrder[]; run: RunName }) {
  const state = useJsonData<MatchingRunPage>(`runs/${run}/${order.reference}.json`);
  return (
    <DataState state={state} title="Shortlist">
      {(page) => <Review page={page} order={order} orders={orders} run={run} />}
    </DataState>
  );
}

function Review({ page, order, orders, run }: { page: MatchingRunPage; order: InboxOrder; orders: InboxOrder[]; run: RunName }) {
  const { shortlist, qualified, target, thin, external, stop_reason } = page.result;
  const decisions = useRecruiterDecisions(`${run}/${order.reference}`, shortlist.map((s) => s.candidate_id));
  const { accepted, rejected, open } = decisions.counts;
  return (
    <>
      <PageHeader
        title={`Shortlist: ${order.title}`}
        finding={`${order.client}. ${shortlist.length} people; ${qualified} qualified against a target of ${target}${thin ? ", so the list is thin" : ""}.`}
        actions={<a className="button" href={hrefFor("run", order.reference, run)}>Replay how it was built</a>}
      />
      <OrderPicker orders={orders} reference={order.reference} onPick={(next) => (window.location.hash = hrefFor("shortlist", next, run))} />
      <RunTabs page="shortlist" reference={order.reference} run={run} hasClaudeRun={order.has_claude_run} />
      <div className="notice decision-bar">
        <p>
          <strong role="status">{accepted} accepted, {rejected} rejected, {open} open.</strong>{" "}
          Your decisions are kept only in this browser. Nothing is sent, saved to the pipeline or forwarded to anyone.
        </p>
        <button type="button" className="button" onClick={decisions.clear} disabled={accepted + rejected === 0}>Clear decisions</button>
      </div>
      {external && (
        <Panel title="Search outside the database" meta={`Written because ${stop_reason}. For the recruiter to run by hand.`}>
          <ExternalSearchStrings search={external} />
        </Panel>
      )}
      {shortlist.length ? (
        <ol className="candidates">
          {shortlist.map((entry) => (
            <ShortlistCandidate key={entry.candidate_id} entry={entry} decision={decisions.decisionOf(entry.candidate_id)} onToggle={(d) => decisions.toggle(entry.candidate_id, d)} />
          ))}
        </ol>
      ) : (
        <p className="empty">This run shortlisted nobody.</p>
      )}
      {!external && <p className="panel-note">No external search strings: the loop writes them only when its shortlist stays thin after every retry. <a href="#/shortlist/COR-6885">See the order where it did</a>.</p>}
    </>
  );
}
