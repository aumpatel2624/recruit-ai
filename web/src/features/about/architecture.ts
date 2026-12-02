/** The pipeline as lanes of stages, for the diagram. Module paths are those of docs/code-map.md. */
export interface Box {
  name: string;
  does: string;
  module: string;
  model?: string;
}

export const LANES: { name: string; boxes: Box[] }[] = [
  {
    name: "Job orders",
    boxes: [
      { name: "Sources", does: "Forwarded email with Word attachments, Excel sheets, VMS exports", module: "data/synthetic/job_orders" },
      { name: "Parser", does: "Typed record per order, each field parsed or not found", module: "recruit_ai/parser" },
      { name: "Priority queue", does: "VMS orders first, then urgency and deadline", module: "parser/priority_queue.py" },
    ],
  },
  {
    name: "Resumes",
    boxes: [
      { name: "Extraction", does: "Profile from PDF, DOCX or TXT", module: "recruit_ai/ingest", model: "Optional: Claude Sonnet" },
      { name: "Redaction and de-duplication", does: "Contact details removed before indexing; one person per set of records", module: "ingest/duplicate_detection.py" },
      { name: "Candidate database", does: "SQLite with full-text index and local embeddings", module: "ingest/candidate_database.py" },
    ],
  },
  {
    name: "Matching",
    boxes: [
      { name: "Search plan and retrieval", does: "Queries and filters; keyword and embedding results fused", module: "recruit_ai/search", model: "Optional: Claude Opus writes the plan" },
      { name: "Evidence gate and scoring", does: "Only people with evidence for every must-have are scored", module: "recruit_ai/match", model: "Optional: Claude Opus scores" },
      { name: "Quality check and retry", does: "Below target, rewrite the search, at most 4 rounds, then external search strings", module: "match/order_matching.py" },
      { name: "Recruiter decision", does: "Nobody is forwarded without a recorded accept", module: "match/recruiter_decisions.py" },
    ],
  },
];
