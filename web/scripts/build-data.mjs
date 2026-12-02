// Runs the Python data build. Uses $PYTHON, else the repository's .venv, else python3.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { delimiter, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = dirname(dirname(fileURLToPath(import.meta.url)));
const root = dirname(web);
const venv = join(root, ".venv", "bin", "python");
const python = process.env.PYTHON ?? (existsSync(venv) ? venv : "python3");

const run = spawnSync(python, ["-m", "data_build"], {
  cwd: root,
  stdio: "inherit",
  env: { ...process.env, PYTHONPATH: [root, web].join(delimiter) },
});
if (run.error) console.error(run.error.message);
process.exit(run.status ?? 1);
