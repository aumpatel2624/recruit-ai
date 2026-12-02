import type { InboxOrder } from "../../data/types/jobOrder";

export function inboxTotals(orders: InboxOrder[]) {
  return {
    vms: orders.filter((o) => o.vms).length,
    urgent: orders.filter((o) => o.urgent).length,
    awaiting: orders.filter((o) => o.match?.status === "awaiting_recruiter").length,
    thin: orders.filter((o) => o.match?.thin).length,
  };
}
