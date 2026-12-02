import type { ReactNode } from "react";
import type { Inbox, InboxOrder } from "../data/types/jobOrder";
import { useJsonData } from "../data/useJsonData";
import { DataState } from "./DataState";
import { PageHeader } from "./PageHeader";

/** Resolve the job order named in the route; with none named, the head of the queue. */
export function OrderScreen({ reference, title, children }: {
  reference: string | null;
  title: string;
  children: (order: InboxOrder, orders: InboxOrder[]) => ReactNode;
}) {
  const inbox = useJsonData<Inbox>("inbox.json");
  return (
    <DataState state={inbox} title={title}>
      {({ orders }) => {
        const order = reference ? orders.find((o) => o.reference === reference) : orders[0];
        if (order) return children(order, orders);
        return <PageHeader title="No such job order" finding={<>Nothing in the queue has the reference {reference}. <a href="#/inbox">Open the inbox</a>.</>} />;
      }}
    </DataState>
  );
}
