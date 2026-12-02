/**
 * Routes live in the URL's hash, so a reload or a shared link works on GitHub Pages,
 * which serves only real files.
 */
import type { RunName } from "../data/types/matchingRun";

export type Route =
  | { page: "inbox" }
  | { page: "parser"; reference: string | null }
  | { page: "run"; reference: string | null; run: RunName }
  | { page: "shortlist"; reference: string | null; run: RunName }
  | { page: "ingestion"; resume: string | null }
  | { page: "evaluation" }
  | { page: "about" }
  | { page: "missing" };

export type PageName = Exclude<Route["page"], "missing">;

const RUN_NAMES: RunName[] = ["rules", "claude", "rules-same-orders"];
const SAFE = /^[A-Za-z0-9_~-]+$/;

export function parseRoute(hash: string): Route {
  const parts = hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  const [page = "inbox", first = null, second] = parts;
  if (parts.length > 3 || (first !== null && !SAFE.test(first))) return { page: "missing" };
  const run = (second ?? "rules") as RunName;
  switch (page) {
    case "inbox":
    case "evaluation":
    case "about":
      return first === null ? { page } : { page: "missing" };
    case "parser":
      return second === undefined ? { page, reference: first } : { page: "missing" };
    case "ingestion":
      return second === undefined ? { page, resume: first } : { page: "missing" };
    case "run":
    case "shortlist":
      return RUN_NAMES.includes(run) ? { page, reference: first, run } : { page: "missing" };
    default:
      return { page: "missing" };
  }
}

export function hrefFor(page: PageName, id?: string | null, run?: RunName): string {
  const parts: string[] = [page];
  if (id) parts.push(id);
  if (id && run && run !== "rules") parts.push(run);
  return `#/${parts.join("/")}`;
}
