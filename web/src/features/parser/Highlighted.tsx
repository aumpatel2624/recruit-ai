import { splitByTerms } from "./rawTerms";

export function Highlighted({ text, terms }: { text: string; terms: string[] }) {
  return <>{splitByTerms(text, terms).map((piece, n) => (piece.hit ? <mark key={n}>{piece.text}</mark> : piece.text))}</>;
}
