import type { PageName } from "../routing/routes";

export interface NavigationItem {
  page: PageName;
  label: string;
  /** Screens about one job order keep the order when switching between them. */
  perOrder: boolean;
}

export const NAVIGATION: { group: string; items: NavigationItem[] }[] = [
  {
    group: "Job orders",
    items: [
      { page: "inbox", label: "Inbox", perOrder: false },
      { page: "parser", label: "Parser", perOrder: true },
      { page: "run", label: "Agent run", perOrder: true },
      { page: "shortlist", label: "Shortlist", perOrder: true },
    ],
  },
  {
    group: "Pipeline",
    items: [
      { page: "ingestion", label: "Ingestion", perOrder: false },
      { page: "evaluation", label: "Evaluation", perOrder: false },
      { page: "about", label: "About", perOrder: false },
    ],
  },
];
