import { AboutPage } from "../features/about/AboutPage";
import { EvaluationPage } from "../features/evaluation/EvaluationPage";
import { InboxPage } from "../features/inbox/InboxPage";
import { IngestionPage } from "../features/ingestion/IngestionPage";
import { ResumePageView } from "../features/ingestion/ResumePageView";
import { ParserPage } from "../features/parser/ParserPage";
import { RunPage } from "../features/run/RunPage";
import { ShortlistPage } from "../features/shortlist/ShortlistPage";
import type { Route } from "../routing/routes";
import { PageHeader } from "../shared/PageHeader";

export function PageForRoute({ route }: { route: Route }) {
  switch (route.page) {
    case "inbox":
      return <InboxPage />;
    case "parser":
      return <ParserPage reference={route.reference} />;
    case "run":
      return <RunPage reference={route.reference} run={route.run} />;
    case "shortlist":
      return <ShortlistPage reference={route.reference} run={route.run} />;
    case "ingestion":
      return route.resume ? <ResumePageView id={route.resume} /> : <IngestionPage />;
    case "evaluation":
      return <EvaluationPage />;
    case "about":
      return <AboutPage />;
    case "missing":
      return <PageHeader title="Page not found" finding={<>That address matches no screen. <a href="#/inbox">Open the inbox</a>.</>} />;
  }
}
