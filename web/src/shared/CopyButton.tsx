import { useState } from "react";

export function CopyButton({ text, what }: { text: string; what: string }) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");
  const copy = () =>
    Promise.resolve(navigator.clipboard?.writeText(text) ?? Promise.reject()).then(
      () => setState("copied"),
      () => setState("failed"),
    );
  return (
    <button type="button" className="button" onClick={copy} aria-label={`Copy ${what}`}>
      <span aria-live="polite">{state === "idle" ? "Copy" : state === "copied" ? "Copied" : "Select and copy by hand"}</span>
    </button>
  );
}
