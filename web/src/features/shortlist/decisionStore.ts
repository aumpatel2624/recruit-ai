/** Recruiter decisions, kept in this browser only. The pipeline never sees them. */
export type Decision = "accept" | "reject";
export type Decisions = Record<string, Decision>;

const KEY = "recruit-ai:decisions";
const listeners = new Set<() => void>();
let memory = "{}"; // used when the browser refuses storage

function read(): string {
  try {
    return window.localStorage.getItem(KEY) ?? "{}";
  } catch {
    return memory;
  }
}

function write(value: string) {
  memory = value;
  try {
    window.localStorage.setItem(KEY, value);
  } catch {
    // private browsing or a full quota: the decision lasts until the tab closes
  }
  listeners.forEach((listener) => listener());
}

export function parseDecisions(stored: string): Decisions {
  try {
    const value = JSON.parse(stored);
    if (!value || typeof value !== "object" || Array.isArray(value)) return {};
    return Object.fromEntries(Object.entries(value).filter(([, d]) => d === "accept" || d === "reject")) as Decisions;
  } catch {
    return {};
  }
}

export const decisionStore = {
  read,
  subscribe(listener: () => void) {
    listeners.add(listener);
    window.addEventListener("storage", listener);
    return () => {
      listeners.delete(listener);
      window.removeEventListener("storage", listener);
    };
  },
  /** Setting the decision a key already has clears it. */
  toggle(key: string, decision: Decision) {
    const all = parseDecisions(read());
    if (all[key] === decision) delete all[key];
    else all[key] = decision;
    write(JSON.stringify(all));
  },
  clear(keys: string[]) {
    const all = parseDecisions(read());
    keys.forEach((key) => delete all[key]);
    write(JSON.stringify(all));
  },
};
