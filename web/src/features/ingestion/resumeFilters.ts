import type { ResumeRow } from "../../data/types/ingestion";

export type ResumeFilter = "all" | "duplicates" | "missing" | "warnings";

export function resumeFilters(rows: ResumeRow[]) {
  const records = new Map<string, number>();
  rows.forEach((r) => records.set(r.person, (records.get(r.person) ?? 0) + 1));
  return [
    { key: "all" as const, label: "All", keep: () => true },
    { key: "duplicates" as const, label: "Registered twice", keep: (r: ResumeRow) => records.get(r.person)! > 1 },
    { key: "missing" as const, label: "Missing a contact, notice or pay value", keep: (r: ResumeRow) => r.not_found.some((n) => /email|phone|notice|ctc|city/.test(n)) },
    { key: "warnings" as const, label: "With a warning", keep: (r: ResumeRow) => r.warnings.length > 0 },
  ];
}

export function searchResumes(rows: ResumeRow[], query: string): ResumeRow[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  return rows.filter((r) => words.every((w) => `${r.id} ${r.file} ${r.headline} ${r.city}`.toLowerCase().includes(w)));
}
