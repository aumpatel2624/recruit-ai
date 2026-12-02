import type { TraceEvent, TypedField } from "./trace";

export interface MatchOutcome {
  status: string;
  stop_reason: string;
  rounds: number;
  shortlisted: number;
  qualified: number;
  target: number;
  thin: boolean;
  external: boolean;
}

export interface InboxOrder {
  position: number;
  order_id: string;
  reference: string;
  vms: boolean;
  urgent: boolean;
  urgency_reasons: string[];
  deadline: string | null;
  immediate_joiner: boolean;
  received_on: string | null;
  client: string | null;
  title: string | null;
  format: string;
  file: string;
  positions: number | null;
  fields: { parsed: number; not_found: number };
  match: MatchOutcome | null;
  has_claude_run: boolean;
}

export interface Inbox {
  orders: InboxOrder[];
  sources: number;
  failed_files: number;
}

export type SourceBlock =
  | { kind: "text"; title: string; text: string }
  | { kind: "table"; title: string; rows: string[][] };

export interface JobOrderPage {
  reference: string;
  order: {
    order_id: string;
    source: { file: string; format: string; locator: string };
    vms: boolean;
    urgent: boolean;
    urgency_reasons: string[];
    fields: Record<string, TypedField>;
  };
  source: SourceBlock[];
  steps: TraceEvent[];
}
