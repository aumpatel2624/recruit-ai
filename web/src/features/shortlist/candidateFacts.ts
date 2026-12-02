import type { ShortlistEntry } from "../../data/types/matchingRun";

/** The line under a candidate's name. A value the resume did not state says so. */
export function candidateFacts(entry: ShortlistEntry): string {
  const known = (value: number | string | null, text: (v: number | string) => string, missing: string) =>
    value === null ? missing : text(value);
  return [
    known(entry.experience_years, (v) => `${v} years`, "experience not stated"),
    known(entry.current_city, String, "city not stated"),
    known(entry.notice_period_days, (v) => `${v} days notice`, "notice not stated"),
    known(entry.expected_ctc_lpa, (v) => `expects ${v} LPA`, "expected pay not stated"),
  ].join(" · ");
}
