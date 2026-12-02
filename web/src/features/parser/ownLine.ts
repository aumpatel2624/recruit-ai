/** In a CSV shown one column per line, the column of the order whose locator is "line N". */
export function ownColumn(locator: string, title: string): number | null {
  const line = /^line (\d+)$/.exec(locator);
  return line && title.startsWith("CSV") ? Number(line[1]) - 1 : null;
}
