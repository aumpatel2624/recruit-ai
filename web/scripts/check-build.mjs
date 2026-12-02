// Fails the build if the bundle grows past its budget or ships a file it must not.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

const dist = join(dirname(dirname(fileURLToPath(import.meta.url))), "dist");
const BUDGET_KB = { js: 130, css: 20 }; // gzipped
const DATA_BUDGET_MB = 10;
const ANSWER_KEY = ["ground_truth.jsonl", "profiles.jsonl", "job_profiles.jsonl", "search_queries.jsonl"];

const files = readdirSync(dist, { recursive: true })
  .map((name) => join(dist, name))
  .filter((path) => statSync(path).isFile());

const problems = [];
const gzipped = { js: 0, css: 0 };
let dataBytes = 0;
for (const path of files) {
  const name = relative(dist, path);
  const kind = name.split(".").pop();
  if (kind in gzipped) gzipped[kind] += gzipSync(readFileSync(path)).length;
  if (name.startsWith("data/")) dataBytes += statSync(path).size;
  if (ANSWER_KEY.some((key) => name.endsWith(key))) problems.push(`answer-key file shipped: ${name}`);
}
for (const [kind, budget] of Object.entries(BUDGET_KB)) {
  const size = gzipped[kind] / 1024;
  console.log(`${kind}: ${size.toFixed(1)} kB gzipped (budget ${budget})`);
  if (size > budget) problems.push(`${kind} bundle is over budget`);
}
console.log(`data: ${(dataBytes / 1e6).toFixed(1)} MB, loaded a file at a time (budget ${DATA_BUDGET_MB})`);
if (dataBytes > DATA_BUDGET_MB * 1e6) problems.push("data is over budget");
for (const required of ["index.html", "data/inbox.json", "data/evaluation.json"]) {
  if (!files.some((path) => relative(dist, path) === required)) problems.push(`missing ${required}`);
}
if (!readFileSync(join(dist, "index.html"), "utf8").includes('src="/recruit-ai/assets/')) {
  problems.push("index.html does not use the /recruit-ai/ base path");
}
for (const problem of problems) console.error(`FAIL: ${problem}`);
process.exit(problems.length ? 1 : 0);
