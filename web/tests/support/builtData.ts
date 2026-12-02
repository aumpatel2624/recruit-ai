/** The data files the build wrote to public/data; run `npm run data` before the tests. */
import { readFileSync } from "node:fs";
import { join } from "node:path";

const root = join(import.meta.dirname, "..", "..", "public", "data");

export function readBuilt<T>(path: string): T {
  return JSON.parse(readFileSync(join(root, path), "utf8")) as T;
}

/** Answer `fetch` from the built files, as the static host does. */
export async function fetchBuilt(url: string | URL | Request): Promise<Response> {
  const path = String(url).split("/data/")[1];
  try {
    return new Response(JSON.stringify(readBuilt(path)), { status: 200 });
  } catch {
    return new Response("not found", { status: 404 });
  }
}
