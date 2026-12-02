import type { ReactNode } from "react";

export type Tone = "neutral" | "positive" | "warning" | "negative";

export function Pill({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return <span className={`pill pill-${tone}`}>{children}</span>;
}
