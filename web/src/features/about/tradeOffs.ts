export const TRADE_OFFS: { choice: string; gain: string; cost: string }[] = [
  { choice: "Fixed rules by default, Claude as an option", gain: "Runs offline, free and repeatable; every decision can be read in the code.", cost: "The parser fails on wording and layouts it was not written for. There is no model fallback for it." },
  { choice: "Evidence gate before scoring", gain: "Nobody is scored on a skill the resume does not name.", cost: "A person missing one must-have word is never scored, and the rules cannot tell “used Kubernetes” from “no Kubernetes experience”." },
  { choice: "Hybrid search as the default", gain: "Close to keyword search on queries made of skill names, and far ahead of it on paraphrased ones.", cost: "Embeddings alone beat hybrid on paraphrased queries, and keywords alone beat it on skill-name queries." },
  { choice: "SQLite and a local embedding model", gain: "No service to run, no resume text leaves the machine.", cost: "Vectors are held in memory; fine for hundreds of people, untested at scale." },
  { choice: "A recruiter decides", gain: "The pipeline proposes and explains; only accepted people are forwarded.", cost: "Nothing is automatic, by design." },
  { choice: "A static replay instead of a live backend", gain: "No server, login, key or running cost; what you see is what was committed.", cost: "You cannot run your own job order here. Accept and reject stay in your browser." },
];
