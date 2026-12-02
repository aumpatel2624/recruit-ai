import { useEffect, useRef } from "react";
import { Highlighted } from "./Highlighted";

/** A spreadsheet-like source. With an own column, only that column is marked, and it is scrolled into view. */
export function SourceTable({ title, rows, terms, own }: { title: string; rows: string[][]; terms: string[]; own: number | null }) {
  const scroller = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const box = scroller.current;
    const cell = box?.querySelector<HTMLElement>("td.own-line");
    const first = cell?.parentElement?.firstElementChild as HTMLElement | undefined;
    if (box && cell && first) box.scrollLeft = cell.offsetLeft - first.offsetWidth;
  }, [own, rows]);
  return (
    <div className="sheet-scroll" ref={scroller} tabIndex={0} role="region" aria-label={title}>
      <table className={`source-table ${own === null ? "" : "source-by-column"}`}>
        <tbody>
          {rows.map((row, r) => (
            <tr key={r}>
              {row.map((cell, c) => (
                <td key={c} className={c === own ? "own-line" : undefined}>
                  <Highlighted text={cell} terms={own === null || c === own ? terms : []} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
