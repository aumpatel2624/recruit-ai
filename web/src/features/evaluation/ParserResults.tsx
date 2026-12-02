import type { EvaluationReport } from "../../data/types/evaluation";
import { label } from "../../format/fieldLabels";
import { percent, ratio } from "../../format/formatValues";
import { ShareBar } from "../../shared/ShareBar";
import { DataTable } from "./DataTable";

export function ParserResults({ parsing }: { parsing: EvaluationReport["parsing"] }) {
  const { synthetic, heldout } = parsing;
  const bar = (f: { stated_correct: number; stated_total: number }) =>
    f.stated_total ? <ShareBar share={f.stated_correct / f.stated_total} text={ratio(f.stated_correct, f.stated_total)} weak={f.stated_correct / f.stated_total < 0.8} /> : "–";
  return (
    <>
      <DataTable
        caption="Held-out orders by writing style"
        head={["Writing style", "Orders found", "Stated values read correctly"]}
        rows={Object.entries(heldout.styles ?? {}).map(([style, s]) => ({
          key: style,
          weak: s.share < 0.8,
          cells: [label(style), ratio(s.found, s.orders), `${ratio(s.stated_correct, s.stated_total)} (${percent(s.share)})`],
        }))}
      />
      <DataTable
        caption="Stated values read correctly, field by field"
        textColumns={[1, 2]}
        head={["Field", "Synthetic", "Held-out"]}
        rows={Object.keys(heldout.fields).map((name) => ({ key: name, cells: [label(name), bar(synthetic.fields[name]), bar(heldout.fields[name])] }))}
      />
      <h3>Held-out files that yielded nothing</h3>
      <ul className="problem-list">
        {heldout.problems.map((p) => <li key={p.file}><span className="mono">{p.file}</span><span>{p.report}</span></li>)}
      </ul>
    </>
  );
}
