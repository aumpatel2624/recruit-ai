import { useId } from "react";
import type { InboxOrder } from "../data/types/jobOrder";

/** Switch the job order a screen shows, in queue order. */
export function OrderPicker({ orders, reference, onPick }: { orders: InboxOrder[]; reference: string; onPick: (reference: string) => void }) {
  const id = useId();
  const index = orders.findIndex((o) => o.reference === reference);
  const step = (by: number) => onPick(orders[index + by].reference);
  return (
    <div className="order-picker">
      <button type="button" className="button button-square" onClick={() => step(-1)} disabled={index <= 0} aria-label="Previous job order in the queue">
        ‹
      </button>
      <label htmlFor={id} className="visually-hidden">Job order</label>
      <select id={id} name="job-order" value={reference} onChange={(e) => onPick(e.target.value)}>
        {orders.map((o) => (
          <option key={o.reference} value={o.reference}>
            {o.position}. {o.reference} · {o.title} · {o.client}
            {o.has_claude_run ? " · Claude run" : ""}
          </option>
        ))}
      </select>
      <button type="button" className="button button-square" onClick={() => step(1)} disabled={index < 0 || index >= orders.length - 1} aria-label="Next job order in the queue">
        ›
      </button>
    </div>
  );
}
