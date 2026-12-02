/** The fields shown when comparing two registrations of one person. */
export const DUPLICATE_FIELDS = [
  "name", "email", "phone", "headline", "current_city", "skills", "experience_years",
  "notice_period_days", "expected_ctc_lpa", "history", "education",
];

/** The fields the extraction evaluation scores on the 20 resumes read by both backends. */
export const COMPARED_FIELDS = [
  "headline", "skills", "experience_years", "notice_period_days", "current_ctc_lpa",
  "expected_ctc_lpa", "history", "education",
];
