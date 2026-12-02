/** How figures are written across the console. */
const integer = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });

export const count = (value: number) => integer.format(value);

export const percent = (share: number, digits = 1) => `${(share * 100).toFixed(digits)}%`;

export const ratio = (part: number, whole: number) => `${count(part)} of ${count(whole)}`;

export const sentence = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

export const usd = (value: number) => (value === 0 ? "$0.00" : `$${value.toFixed(value < 0.1 ? 4 : 2)}`);

export function duration(seconds: number): string {
  if (seconds < 0.001) return "under 1 ms";
  if (seconds < 1) return `${Math.round(seconds * 1000)} ms`;
  return `${seconds.toFixed(1)} s`;
}

/** A trace or profile value as one line of text; a missing value is a dash. */
export function plainValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "–";
  if (typeof value === "boolean") return value ? "yes" : "no";
  if (Array.isArray(value)) return value.length ? value.map(plainValue).join(", ") : "–";
  if (typeof value === "object") {
    return Object.values(value as Record<string, unknown>)
      .filter((v) => v !== null && v !== "")
      .map(plainValue)
      .join(", ");
  }
  return String(value);
}
