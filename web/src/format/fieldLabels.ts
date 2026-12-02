/** Words for the field names, states and reasons that the pipeline writes. */
const LABELS: Record<string, string> = {
  client: "Client",
  client_ref: "Client reference",
  title: "Title",
  positions: "Positions",
  must_have: "Must-have skills",
  good_to_have: "Good-to-have skills",
  min_experience_years: "Minimum experience, years",
  max_experience_years: "Maximum experience, years",
  city: "City",
  work_mode: "Work mode",
  budget_max_lpa: "Budget ceiling, LPA",
  immediate_joiner: "Immediate joiner",
  close_within_days: "Close within, days",
  max_notice_days: "Maximum notice, days",
  effective_notice_limit_days: "Notice limit applied, days",
  stated_urgent: "Marked urgent",
  received_on: "Received on",
  deadline: "Deadline",
  source_format: "Source format",
  name: "Name",
  email: "Email",
  phone: "Phone",
  headline: "Headline",
  current_city: "Current city",
  preferred_cities: "Preferred cities",
  open_to_relocate: "Open to relocate",
  skills: "Skills",
  experience_years: "Experience, years",
  stated_experience_years: "Experience as stated",
  history_experience_years: "Experience from job history",
  notice_period_days: "Notice period, days",
  current_ctc_lpa: "Current pay, LPA",
  expected_ctc_lpa: "Expected pay, LPA",
  history: "Job history",
  education: "Education",
  certifications: "Certifications",
  experience: "Experience",
  location: "Location",
  notice: "Notice",
  budget: "Budget",
  vms: "VMS order",
  stated_priority: "marked urgent",
  deadline_within_days: "close deadline",
  name_and_history: "same name and job history",
  name_education_skills: "same name, education and skills",
  identical_text: "identical text",
  awaiting_recruiter: "Awaiting recruiter",
  blocked_no_must_have: "Blocked: no must-have skills",
  not_parsed: "Not parsed",
  matched: "Matched",
};

/** Where the pipeline took a value from. */
export const originText = (origin: string) => (origin === "derived" ? "derived from other fields" : `from ${origin}`);

/** A label inside a sentence: lower first letter, abbreviations kept. */
export const labelInSentence = (key: string) => {
  const words = label(key);
  return /^[A-Z]{2}/.test(words) ? words : words.charAt(0).toLowerCase() + words.slice(1);
};

export function label(key: string): string {
  const known = LABELS[key];
  if (known) return known;
  const words = key.replace(/[_.]+/g, " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}
