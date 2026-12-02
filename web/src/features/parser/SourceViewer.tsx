import type { SourceBlock } from "../../data/types/jobOrder";
import { Highlighted } from "./Highlighted";
import { ownColumn } from "./ownLine";
import { SourceTable } from "./SourceTable";

/** The raw source file, with the wording of the selected field marked. */
export function SourceViewer({ blocks, terms, locator }: { blocks: SourceBlock[]; terms: string[]; locator: string }) {
  return (
    <div className="source">
      {blocks.map((block) => (
        <figure key={block.title} className="source-block">
          <figcaption>{block.title}</figcaption>
          {block.kind === "text" ? (
            <pre tabIndex={0}><Highlighted text={block.text} terms={terms} /></pre>
          ) : (
            <SourceTable title={block.title} rows={block.rows} terms={terms} own={ownColumn(locator, block.title)} />
          )}
        </figure>
      ))}
    </div>
  );
}
