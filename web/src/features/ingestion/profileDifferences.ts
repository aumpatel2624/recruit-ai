import type { CandidateProfile } from "../../data/types/ingestion";

/** The fields on which any of the profiles disagrees with the first. */
export function differingFields(profiles: CandidateProfile[], fields: string[]): Set<string> {
  const text = (profile: CandidateProfile, name: string) => JSON.stringify(profile[name]?.value ?? null);
  return new Set(fields.filter((name) => profiles.some((p) => text(p, name) !== text(profiles[0], name))));
}
