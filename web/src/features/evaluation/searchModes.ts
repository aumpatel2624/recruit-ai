import type { SearchMode } from "../../data/types/evaluation";

export const SEARCH_MODES: [SearchMode, string][] = [
  ["hybrid", "Hybrid (default)"],
  ["keyword", "Keywords only"],
  ["semantic", "Embeddings only"],
];

export const QUERY_GROUPS = [
  ["all", "All queries"],
  ["paraphrase", "Paraphrased"],
  ["vague", "Vague"],
] as const;

export const differenceName = (key: string) =>
  key.split(" - ").map((mode) => SEARCH_MODES.find(([m]) => m === mode)?.[1] ?? mode).join(" minus ");
