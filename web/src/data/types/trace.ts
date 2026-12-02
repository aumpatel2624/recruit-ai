/** One line of a pipeline trace. The schema is described in docs/parser.md. */
export interface TraceEvent<Data = Record<string, any>> {
  v: number;
  seq: number;
  step: string;
  level: "info" | "warning" | "error";
  source_file: string | null;
  order_id: string | null;
  message: string;
  data: Data;
}

/** A value read from a source, with how it was found. */
export interface TypedField<Value = unknown> {
  value: Value;
  status: string;
  origin: string | null;
  raw: unknown;
}

export interface ModelUsage {
  calls: number;
  cache_hits: number;
  failures: number;
  fallbacks: number;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
  seconds: number;
}
