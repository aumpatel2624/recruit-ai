import { useState } from "react";
import type { InboxOrder, JobOrderPage } from "../../data/types/jobOrder";
import { useJsonData } from "../../data/useJsonData";
import { labelInSentence } from "../../format/fieldLabels";
import { hrefFor } from "../../routing/routes";
import { DataState } from "../../shared/DataState";
import { OrderPicker } from "../../shared/OrderPicker";
import { OrderScreen } from "../../shared/OrderScreen";
import { PageHeader } from "../../shared/PageHeader";
import { Panel } from "../../shared/Panel";
import { TraceSteps } from "../../shared/TraceSteps";
import { ParsedRecord } from "./ParsedRecord";
import { rawTerms } from "./rawTerms";
import { SourceViewer } from "./SourceViewer";

export function ParserPage({ reference }: { reference: string | null }) {
  return (
    <OrderScreen reference={reference} title="Parser">
      {(order, orders) => <ParserOrder key={order.reference} order={order} orders={orders} />}
    </OrderScreen>
  );
}

function ParserOrder({ order, orders }: { order: InboxOrder; orders: InboxOrder[] }) {
  const state = useJsonData<JobOrderPage>(`orders/${order.reference}.json`);
  const [selected, setSelected] = useState<string | null>("must_have");
  return (
    <DataState state={state} title="Parser">
      {(page) => {
        const missing = Object.entries(page.order.fields).filter(([, f]) => f.status === "not_found");
        return (
          <>
            <PageHeader
              title={`Parser: ${order.title}`}
              finding={missing.length ? `${order.client}. Not found in the source: ${missing.map(([n]) => labelInSentence(n)).join("; ")}.` : `${order.client}. Every field was found in the source.`}
              actions={<a className="button button-primary" href={hrefFor("run", order.reference)}>Replay the agent run</a>}
            />
            <OrderPicker orders={orders} reference={order.reference} onPick={(next) => (window.location.hash = hrefFor("parser", next))} />
            <div className="parser-columns">
              <Panel title="Raw source" meta={<span><span className="mono">{page.order.source.file}</span>, {page.order.source.locator}</span>}>
                <SourceViewer blocks={page.source} locator={page.order.source.locator} terms={rawTerms(page.order.fields[selected ?? ""])} />
              </Panel>
              <Panel title="Structured record" meta="Select a field to mark its wording in the source">
                <ParsedRecord fields={page.order.fields} selected={selected} onSelect={setSelected} />
              </Panel>
            </div>
            <Panel title="Parser steps" meta={`${page.steps.length} trace events, fixed rules, no model`}>
              <TraceSteps steps={page.steps} />
            </Panel>
          </>
        );
      }}
    </DataState>
  );
}
