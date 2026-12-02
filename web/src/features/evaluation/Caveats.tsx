export function Caveats() {
  return (
    <ul className="prose-list">
      <li>Everything is synthetic. Nothing here measures accuracy on real job orders or resumes.</li>
      <li>On the synthetic set one project wrote the data, the extraction rules, the matching checks and the labelling rule, and the rule backend's score weights were adjusted once against that answer key. Read those figures as coverage.</li>
      <li>The held-out set is small and was written by an AI coding agent that had read parts of the code: held out from tuning, not blind.</li>
      <li>The matching checks use the thresholds of the rule that labels who is strong, so they do not test hiring judgement.</li>
      <li>Relevance of a search query is one person's reading of what it asks for.</li>
    </ul>
  );
}
