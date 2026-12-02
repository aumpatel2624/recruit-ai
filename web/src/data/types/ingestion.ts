import type { ModelUsage, TraceEvent, TypedField } from "./trace";

export type CandidateProfile = Record<string, TypedField>;

export interface DuplicateRecord {
  id: string;
  file: string;
  profile: CandidateProfile;
  matched: { candidate_id: string; reasons: string[] }[];
}

export interface IngestionSummary {
  extractor: string;
  embedder: string;
  counts: { added: number; unchanged: number; skipped: number; failed: number; duplicates: number };
  people: number;
  formats: Record<string, number>;
  steps: Record<string, number>;
  duplicate_reasons: Record<string, number>;
  duplicates: { person: string; records: DuplicateRecord[] }[];
}

export interface ResumeRow {
  id: string;
  file: string;
  person: string;
  headline: string | null;
  city: string | null;
  experience: number | null;
  skills: number;
  not_found: string[];
  warnings: string[];
}

export interface ResumePage {
  id: string;
  file: string;
  person: string;
  profile: CandidateProfile;
  warnings: string[];
  text: string;
  steps: TraceEvent[];
}

export interface ModelCall {
  model: string;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
  seconds: number;
}

export interface ExtractionComparison {
  usage: ModelUsage;
  resumes: {
    id: string;
    file: string;
    call: ModelCall | null;
    claude: CandidateProfile;
    rules: CandidateProfile;
  }[];
}
