import type { InboxOrder } from "../../data/types/jobOrder";

export type InboxFilter = "all" | "vms" | "urgent" | "gaps" | "retried" | "claude";

export const INBOX_FILTERS: { key: InboxFilter; label: string; keep: (order: InboxOrder) => boolean }[] = [
  { key: "all", label: "All", keep: () => true },
  { key: "vms", label: "VMS", keep: (o) => o.vms },
  { key: "urgent", label: "Urgent", keep: (o) => o.urgent },
  { key: "gaps", label: "Thin shortlist", keep: (o) => Boolean(o.match?.thin) },
  { key: "retried", label: "Search retried", keep: (o) => (o.match?.rounds ?? 0) > 1 },
  { key: "claude", label: "Has a Claude run", keep: (o) => o.has_claude_run },
];

export function filterOrders(orders: InboxOrder[], filter: InboxFilter, query: string): InboxOrder[] {
  const keep = INBOX_FILTERS.find((f) => f.key === filter)!.keep;
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  return orders.filter((order) => {
    const text = `${order.reference} ${order.title} ${order.client} ${order.file}`.toLowerCase();
    return keep(order) && words.every((word) => text.includes(word));
  });
}
