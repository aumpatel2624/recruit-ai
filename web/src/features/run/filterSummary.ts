import { label } from "../../format/fieldLabels";
import { plainValue } from "../../format/formatValues";

const FILTER_LABELS: Record<string, string> = {
  skills: "Skills required",
  min_experience: "Experience from, years",
  max_experience: "Experience to, years",
  max_notice_days: "Notice at most, days",
  max_expected_lpa: "Expected pay at most, LPA",
  cities: "Cities",
  relocation: "Willing to relocate counts",
  include_unknown: "Keep people with a missing value",
};

/** The search filters of a plan as label and value pairs; empty filters are left out. */
export function filterSummary(filters: Record<string, unknown>): [string, string][] {
  return Object.entries(filters)
    .filter(([, value]) => value !== null && value !== undefined && !(Array.isArray(value) && !value.length))
    .map(([key, value]) => [FILTER_LABELS[key] ?? label(key), plainValue(value)]);
}
