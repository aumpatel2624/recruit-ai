import type { PageName } from "../routing/routes";

const PATHS: Record<PageName, string> = {
  inbox: "M2.5 9.5 4.5 3h7l2 6.5M2.5 9.5V13h11V9.5M2.5 9.5h3l1 1.5h3l1-1.5h3",
  parser: "M3 2.5h6.5L13 6v7.5H3zM9.5 2.5V6H13M5.5 8.5h5M5.5 11h3.5",
  run: "M4 3v10M4 4.5h5M4 8h8M4 11.5h6",
  shortlist: "M2.5 4 4 5.5 6.5 3M8.5 4.5h5M2.5 9.5 4 11l2.5-2.5M8.5 10h5",
  ingestion: "M8 2.5v7M5 7l3 3 3-3M2.5 10.5v3h11v-3",
  evaluation: "M2.5 13.5h11M4.5 13.5v-4M8 13.5v-9M11.5 13.5v-6",
  about: "M8 14a6 6 0 1 0 0-12 6 6 0 0 0 0 12zM8 7.5V11M8 5v.2",
};

export function NavigationIcon({ page }: { page: PageName }) {
  return (
    <svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[page]} />
    </svg>
  );
}
