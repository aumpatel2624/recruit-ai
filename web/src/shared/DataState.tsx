import type { ReactNode } from "react";
import type { JsonState } from "../data/useJsonData";
import { PageHeader } from "./PageHeader";

/** Show the loading or error state of a data file, and the content once it is here. */
export function DataState<T>({ state, title, children }: { state: JsonState<T>; title: string; children: (data: T) => ReactNode }) {
  if (state.status === "ready") return <>{children(state.data)}</>;
  return (
    <>
      <PageHeader title={title} />
      {state.status === "loading" ? (
        <div className="loading" role="status">
          <span className="visually-hidden">Loading {title}</span>
          {[0, 1, 2, 3].map((n) => (
            <span className="loading-bar" key={n} />
          ))}
        </div>
      ) : (
        <div className="notice" role="alert">
          <p>Could not load this data: {state.message}.</p>
          <button type="button" className="button" onClick={state.retry}>
            Retry
          </button>
        </div>
      )}
    </>
  );
}
