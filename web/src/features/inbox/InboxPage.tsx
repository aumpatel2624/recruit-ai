import { useState } from "react";
import type { Inbox } from "../../data/types/jobOrder";
import { useJsonData } from "../../data/useJsonData";
import { DataState } from "../../shared/DataState";
import { FilterChips } from "../../shared/FilterChips";
import { PageHeader } from "../../shared/PageHeader";
import { StatStrip } from "../../shared/StatStrip";
import { filterOrders, INBOX_FILTERS, type InboxFilter } from "./inboxFilters";
import { InboxTable } from "./InboxTable";
import { inboxTotals } from "./inboxTotals";

export function InboxPage() {
  const state = useJsonData<Inbox>("inbox.json");
  return (
    <DataState state={state} title="Job order inbox">
      {(inbox) => <InboxContent inbox={inbox} />}
    </DataState>
  );
}

function InboxContent({ inbox }: { inbox: Inbox }) {
  const [filter, setFilter] = useState<InboxFilter>("all");
  const [query, setQuery] = useState("");
  const shown = filterOrders(inbox.orders, filter, query);
  const totals = inboxTotals(inbox.orders);
  return (
    <>
      <PageHeader
        title="Job order inbox"
        finding={`${inbox.orders.length} job orders parsed from ${inbox.sources} source files, ${inbox.failed_files} files failed. VMS orders are queued first.`}
        actions={<a className="button button-primary" href={`#/run/${inbox.orders[0].reference}`}>Replay the first order</a>}
      />
      <StatStrip
        label="Queue totals"
        stats={[
          { label: "VMS orders", value: totals.vms, note: `queue positions 1 to ${totals.vms}` },
          { label: "Urgent", value: totals.urgent, note: `of ${inbox.orders.length} orders` },
          { label: "Shortlists awaiting a recruiter", value: totals.awaiting, note: "nobody is forwarded without an accept" },
          { label: "Thin after every retry", value: totals.thin, note: "external search strings written" },
        ]}
      />
      <div className="toolbar">
        <FilterChips label="Show" selected={filter} onSelect={setFilter} options={INBOX_FILTERS.map((f) => ({ key: f.key, label: f.label, count: inbox.orders.filter(f.keep).length }))} />
        <input type="search" name="order-search" className="search" placeholder="Search title, client or reference" aria-label="Search job orders" value={query} onChange={(e) => setQuery(e.target.value)} />
      </div>
      <p className="result-count" role="status">{shown.length} of {inbox.orders.length} orders</p>
      {shown.length ? <InboxTable orders={shown} /> : <p className="empty">No job order matches this filter and search.</p>}
    </>
  );
}
