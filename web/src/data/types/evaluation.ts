/** The parts of data/evaluation/report.json that the dashboard reads. */
import type { ModelUsage } from "./trace";

export interface FieldAccuracy {
  correct: number;
  total: number;
  stated_correct: number;
  stated_total: number;
}

export interface ParserResult {
  orders: number;
  parsed: number;
  found: number;
  extra: number;
  missed: string[];
  failed_files: string[];
  problems: { file: string; report: string }[];
  overall: { stated_correct: number; stated_total: number; share: number };
  fields: Record<string, FieldAccuracy>;
  styles?: Record<string, { orders: number; found: number; stated_correct: number; stated_total: number; share: number }>;
}

export interface RankingSummary {
  orders: number;
  orders_with_a_strong_person: number;
  strong_people: number;
  strong_found: number;
  recall_at_20_mean: number;
  first_strong_missing: number;
  first_strong_median_rank: number | null;
  first_strong_mrr: number;
  shortlist_rows: number;
  shortlist_strong: number;
  shortlist_fit: number;
  shortlist_strong_possible: number;
  precision_strong: number;
  precision_fit: number;
  orders_without_a_shortlist: number;
}

export interface LoopSummary {
  ran: number;
  rounds: number;
  retries: number;
  orders_retried: number;
  thin: number;
  not_parsed: number;
  blocked: number;
  seconds: { p50: number };
}

export interface EvaluatedOrder {
  client_ref: string;
  title: string;
  style: string | null;
  status: string;
  strong_people: number;
  strong_found: number;
  recall_at_20: number | null;
  shortlist_rows: number;
  shortlist_strong: number;
}

export interface MatchingSet {
  summary: RankingSummary;
  loop: LoopSummary;
  orders: EvaluatedOrder[];
  search_baselines?: Record<string, RankingSummary>;
}

export interface SearchScores {
  precision_at_10: number;
  family_precision_at_10: number;
  recall_at_20: number;
  capped_recall_at_20: number;
  reciprocal_rank: number;
  nothing_relevant_in_top_10: number;
}

export type SearchMode = "hybrid" | "keyword" | "semantic";

export interface QueryGroup {
  queries: number;
  chance: number;
  modes: Record<SearchMode, SearchScores>;
  differences: Record<string, { difference: number; low: number; high: number; n: number; better: number; worse: number }>;
}

export interface Accuracy {
  correct: number;
  total: number;
  messy_correct: number;
  messy_total: number;
  invented: number;
}

export interface PairScores {
  predicted: number;
  correct: number;
  actual: number;
  precision: number;
  recall: number;
}

export interface BackendOrderResult {
  strong_people: number;
  shortlist_rows: number;
  shortlist_strong: number;
  shortlist_fit: number;
  qualified: number;
  scored: number;
  rounds: number;
}

export interface EvaluationReport {
  generated_on: string;
  embedder: string;
  data: { resumes: number; people: number; synthetic_orders: number; heldout_orders: number; heldout_queries: number };
  parsing: { synthetic: ParserResult; heldout: ParserResult };
  ingestion: {
    extraction: Record<string, Accuracy>;
    duplicates: Record<string, PairScores>;
    retrieval: Record<string, number>;
  };
  matching: {
    synthetic: MatchingSet;
    heldout_end_to_end: MatchingSet;
    heldout_true_requirements: MatchingSet;
  };
  queries: {
    summary: Record<"all" | "paraphrase" | "vague", QueryGroup>;
    queries: { query_id: string; kind: string; query: string; relevant_skills: string[]; modes: Record<SearchMode, SearchScores> }[];
  };
  usage: { calls: number; input_tokens: number; output_tokens: number; cost_usd: number; note: string };
  claude: {
    status: string;
    measured_on: string;
    model: string;
    usage: ModelUsage;
    cost_per_order_usd: number;
    summary: RankingSummary;
    rules_on_the_same_orders: { summary: RankingSummary };
    comparison: {
      client_ref: string;
      title: string;
      claude: BackendOrderResult;
      rules: BackendOrderResult;
      top10_shared: number;
      top10_only_claude: { candidate_id: string; truth: string }[];
      top10_only_rules: { candidate_id: string; truth: string }[];
    }[];
    extraction: {
      status: string;
      model: string;
      resumes: number;
      answered_by_model: number;
      messy: number;
      usage: ModelUsage;
      call_seconds: { p50: number };
      fields: Record<string, { claude: Accuracy; rules: Accuracy }>;
      disagreements: { candidate_id: string; field: string; truth: unknown; claude: unknown; rules: unknown; claude_right: boolean; rules_right: boolean }[];
    };
  };
}
