import type { TraceEvent } from "../../data/types/trace";
import { count, duration, usd } from "../../format/formatValues";

/** Tokens, cost and time of the model calls behind a stage. */
export function ModelCallNote({ calls }: { calls: TraceEvent[] }) {
  return (
    <>
      {calls.map((call) => (
        <p className="model-call" key={call.seq}>
          <span className="mono">{call.data.model}</span>
          <span>{count(call.data.input_tokens)} tokens in</span>
          <span>{count(call.data.output_tokens)} out</span>
          <span>{usd(call.data.cost_usd)}</span>
          <span>{duration(call.data.seconds)}</span>
          {call.data.cached && <span>from cache</span>}
        </p>
      ))}
    </>
  );
}
