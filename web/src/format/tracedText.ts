/** A text the pipeline capped is marked as cut, so it does not read as the whole answer. */
export function tracedText(text: string, cap: number): string {
  return text.length >= cap ? `${text}… (the trace keeps the first ${cap} characters)` : text;
}
