import { PageHeader } from "../../shared/PageHeader";
import { Panel } from "../../shared/Panel";
import { REPOSITORY_URL } from "../../shell/repositoryUrl";
import { ArchitectureDiagram } from "./ArchitectureDiagram";
import { TRADE_OFFS } from "./tradeOffs";

export function AboutPage() {
  return (
    <>
      <PageHeader
        title="About recruit-ai"
        finding="A recruitment pipeline for a fictional staffing firm, built as a portfolio project on synthetic data only."
        actions={<a className="button button-primary" href={REPOSITORY_URL}>Read the code</a>}
      />
      <Panel title="Architecture"><ArchitectureDiagram /></Panel>
      <Panel title="Trade-offs">
        <ul className="trade-offs">
          {TRADE_OFFS.map((t) => (
            <li key={t.choice}>
              <h3>{t.choice}</h3>
              <p><strong>Gains.</strong> {t.gain}</p>
              <p><strong>Costs.</strong> {t.cost}</p>
            </li>
          ))}
        </ul>
      </Panel>
      <Panel title="What you are looking at">
        <p>
          A replay. No model is called, nothing is sent anywhere and there is no account. Candidates, employers,
          clients and the staffing firm are invented; email addresses use reserved example domains and phone numbers a
          fake range. How good the pipeline is, including where it is weak, is on the <a href="#/evaluation">evaluation screen</a>.
        </p>
      </Panel>
    </>
  );
}
