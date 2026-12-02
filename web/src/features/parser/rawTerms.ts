import type { TypedField } from "../../data/types/trace";

/** The source wording a field was read from, as strings to look for in the source. */
export function rawTerms(field: TypedField | undefined): string[] {
  if (!field || field.status === "not_found") return [];
  const raw = field.raw ?? (typeof field.value === "string" || typeof field.value === "number" ? field.value : null);
  const list = Array.isArray(raw) ? raw : [raw];
  return list.filter((v) => v !== null && v !== undefined && String(v).trim() !== "").map(String);
}

/** Split text into plain and matched pieces, longest term first. Short terms match whole words only. */
export function splitByTerms(text: string, terms: string[]): { text: string; hit: boolean }[] {
  if (!terms.length) return [{ text, hit: false }];
  const pattern = [...terms]
    .sort((a, b) => b.length - a.length)
    .map((term) => {
      const body = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      return term.length > 3 ? body : `(?<![A-Za-z0-9])${body}(?![A-Za-z0-9])`;
    })
    .join("|");
  return text
    .split(new RegExp(`(${pattern})`, "i"))
    .map((piece, index) => ({ text: piece, hit: index % 2 === 1 }))
    .filter((piece) => piece.text !== "");
}
