import type { ModelUsage, TraceEvent } from "./trace";

export type RunName = "rules" | "claude" | "rules-same-orders";

export type CheckVerdict = "pass" | "near" | "fail" | "unknown";

export interface Evidence {
  how: string;
  quote: string;
}

export interface ShortlistEntry {
  rank: number;
  candidate_id: string;
  person_id: string;
  other_records: string[];
  headline: string | null;
  experience_years: number | null;
  current_city: string | null;
  notice_period_days: number | null;
  expected_ctc_lpa: number | null;
  score: number;
  qualifies: boolean;
  checks: Record<string, CheckVerdict>;
  evidence: Record<string, Evidence>;
  reasons: string[];
  gaps: string[];
  unsupported: string[];
  scored_by: string;
  found_in_round: number;
}

export interface ExternalSearch {
  naukri: {
    keywords: string;
    optional_keywords: string[];
    experience_min_years: number | null;
    experience_max_years: number | null;
    locations: string[];
    include_willing_to_relocate: boolean;
    max_notice_days: number | null;
    annual_ctc_max_lpa: number | null;
  };
  linkedin: { boolean: string; location_filter: string | null };
  written_by: string;
}

export interface RoleBrief {
  title: string;
  positions: number | null;
  must_have: string[];
  good_to_have: string[];
  min_experience_years: number | null;
  max_experience_years: number | null;
  city: string | null;
  work_mode: string | null;
  budget_max_lpa: number | null;
  effective_notice_limit_days: number | null;
  immediate_joiner: boolean;
}

export interface MatchResult {
  order_id: string;
  position: number;
  vms: boolean;
  urgent: boolean;
  client: string | null;
  brief: RoleBrief;
  target: number;
  status: string;
  stop_reason: string;
  scored: number;
  qualified: number;
  thin: boolean;
  shortlist: ShortlistEntry[];
  external: ExternalSearch | null;
}

export interface MatchingRunPage {
  run: RunName;
  result: MatchResult;
  events: TraceEvent[];
}

export interface RunSummary {
  backend: string;
  model: string | null;
  embedder: string;
  records: number;
  orders: number;
  rounds: number;
  scored: number;
  qualified: number;
  target_met: number;
  thin: number;
  shortlist: number;
  llm: ModelUsage;
  seconds: number;
}

export type RunIndex = Record<RunName, { summary: RunSummary; orders: string[] }>;
