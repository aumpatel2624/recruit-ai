import type { InboxOrder } from "../../data/types/jobOrder";
import { label } from "../../format/fieldLabels";
import { hrefFor } from "../../routing/routes";
import { Pill } from "../../shared/Pill";
import { MatchStatus } from "./MatchStatus";
import { ParseStatus } from "./ParseStatus";

const FORMAT: Record<string, string> = {
  email: "Email",
  excel_tracker: "Excel tracker",
  excel_form: "Excel form",
  vms_json: "VMS JSON",
  vms_csv: "VMS CSV",
};

export function InboxTable({ orders }: { orders: InboxOrder[] }) {
  return (
    <table className="table stacked inbox-table">
      <thead>
        <tr>
          <th scope="col" className="num">Queue</th>
          <th scope="col">Job order</th>
          <th scope="col">Arrived as</th>
          <th scope="col">Priority</th>
          <th scope="col">Parsed</th>
          <th scope="col">Matching</th>
          <th scope="col"><span className="visually-hidden">Open</span></th>
        </tr>
      </thead>
      <tbody>
        {orders.map((order) => (
          <tr key={order.reference}>
            <td className="num cell-rank">{order.position}</td>
            <td className="cell-identity">
              <a className="row-title" href={hrefFor("parser", order.reference)}>{order.title}</a>
              <span className="row-sub">
                {order.client} · <span className="mono">{order.reference}</span>
                {order.positions ? ` · ${order.positions} open` : ""}
              </span>
            </td>
            <td data-label="Arrived as">
              {FORMAT[order.format] ?? label(order.format)}
              <span className="row-sub">{order.received_on ?? "date not stated"}</span>
            </td>
            <td data-label="Priority">
              {order.vms && <Pill>VMS</Pill>} {order.urgent ? <Pill tone="negative">Urgent</Pill> : <span className="muted">Normal</span>}
              {order.deadline && <span className="row-sub">close by {order.deadline}</span>}
              {order.immediate_joiner && <span className="row-sub">immediate joiner</span>}
            </td>
            <td data-label="Parsed"><ParseStatus fields={order.fields} /></td>
            <td data-label="Matching">
              <MatchStatus match={order.match} />
              {order.match && order.match.rounds > 1 && <span className="row-sub">{order.match.rounds} search rounds</span>}
              {order.has_claude_run && <span className="row-sub">Claude run recorded</span>}
            </td>
            <td className="cell-actions">
              <a href={hrefFor("run", order.reference)} aria-label={`Replay the agent run of ${order.reference}`}>Replay</a>
              <a href={hrefFor("shortlist", order.reference)} aria-label={`Shortlist of ${order.reference}`}>Shortlist</a>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
