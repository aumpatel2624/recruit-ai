/** The weakest results of the report, each beside the figure that looks strong. All read from the report. */
import type { EvaluationReport } from "../../data/types/evaluation";
import { percent, ratio } from "../../format/formatValues";

export interface Measure {
  what: string;
  share: number;
  text: string;
}

export interface HeadToHead {
  title: string;
  weak: Measure;
  strong: Measure;
  why: string;
}

export function headToHead(report: EvaluationReport): HeadToHead[] {
  const { parsing, matching, queries, claude } = report;
  const accuracy = (a: { correct: number; total: number }) => ({ share: a.correct / a.total, text: ratio(a.correct, a.total) });
  const heldOut = parsing.heldout;
  const synthetic = parsing.synthetic;
  const recall = (set: typeof matching.synthetic) => ({ share: set.summary.recall_at_20_mean, text: percent(set.summary.recall_at_20_mean) });
  const answered = (mode: "keyword" | "semantic") => {
    const { nothing_relevant_in_top_10: nothing } = queries.summary.all.modes[mode];
    const total = queries.summary.all.queries;
    return { share: nothing / total, text: ratio(nothing, total) };
  };
  return [
    {
      title: "Parser on job orders it was not built against",
      weak: { what: "Held-out: stated values read correctly", share: heldOut.overall.share, text: `${percent(heldOut.overall.share)}, ${heldOut.found} of ${heldOut.orders} orders found` },
      strong: { what: "Synthetic: same author as the rules", share: synthetic.overall.share, text: `${percent(synthetic.overall.share)}, ${synthetic.found} of ${synthetic.orders} orders found` },
      why: "Fixed rules read the layouts they were written for. Prose and other layouts are mostly not read at all.",
    },
    {
      title: "Matching recall at 20, end to end",
      weak: { what: "Held-out orders, parsed by the pipeline", ...recall(matching.heldout_end_to_end) },
      strong: { what: "Synthetic orders", ...recall(matching.synthetic) },
      why: `With the held-out requirements typed in by hand, recall is ${percent(matching.heldout_true_requirements.summary.recall_at_20_mean)}: the parser is the loss.`,
    },
    {
      title: "Search queries with nothing relevant in the top 10 (lower is better)",
      weak: { what: "Keywords only", ...answered("keyword") },
      strong: { what: "Embeddings only", ...answered("semantic") },
      why: "Paraphrased queries share few words with resumes, so keyword search returns little or nothing useful.",
    },
    {
      title: "Claude reading the resume headline",
      weak: { what: "Claude, live run", ...accuracy(claude.extraction.fields.headline.claude) },
      strong: { what: "Offline rules", ...accuracy(claude.extraction.fields.headline.rules) },
      why: "The headline sits in the header block, which is never sent to the model, so it took a summary sentence.",
    },
    {
      title: "Claude reading skills",
      weak: { what: "Claude, live run", ...accuracy(claude.extraction.fields.skills.claude) },
      strong: { what: "Offline rules", ...accuracy(claude.extraction.fields.skills.rules) },
      why: `Only ${claude.extraction.resumes} resumes, in layouts the rules were written for.`,
    },
  ];
}
