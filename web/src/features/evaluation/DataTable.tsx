import type { ReactNode } from "react";

/** A figure table: the first column names the row, the rest are right-aligned. */
export function DataTable({ caption, head, rows, textColumns = [] }: {
  caption: string;
  head: string[];
  rows: { key: string; cells: ReactNode[]; weak?: boolean }[];
  /** Columns after the first that hold words, not figures. */
  textColumns?: number[];
}) {
  const kind = (n: number) => (n === 0 || textColumns.includes(n) ? undefined : "num");
  return (
    <div className="table-scroll" tabIndex={0} role="region" aria-label={caption}>
      <table className="table figure-table">
        <caption>{caption}</caption>
        <thead>
          <tr>{head.map((h, n) => <th scope="col" key={h} className={kind(n)}>{h}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key} className={row.weak ? "weak-row" : ""}>
              {row.cells.map((cell, n) => (n === 0 ? <th scope="row" key={n}>{cell}</th> : <td key={n} className={kind(n)}>{cell}</td>))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
