import { useCallback, useEffect, useState } from "react";
import { fetchJson } from "./fetchJson";

export type JsonState<T> =
  | { status: "loading" }
  | { status: "error"; message: string; retry: () => void }
  | { status: "ready"; data: T };

/** Load a data file; `null` keeps the state at loading until the path is known. */
export function useJsonData<T>(path: string | null): JsonState<T> {
  const [attempt, setAttempt] = useState(0);
  const [loaded, setLoaded] = useState<{ path: string; data?: T; message?: string } | null>(null);
  const retry = useCallback(() => {
    setLoaded(null);
    setAttempt((n) => n + 1);
  }, []);

  useEffect(() => {
    if (!path) return;
    let current = true;
    fetchJson<T>(path).then(
      (data) => current && setLoaded({ path, data }),
      (error: Error) => current && setLoaded({ path, message: error.message }),
    );
    return () => {
      current = false;
    };
  }, [path, attempt]);

  if (!loaded || loaded.path !== path) return { status: "loading" };
  if (loaded.message !== undefined) return { status: "error", message: loaded.message, retry };
  return { status: "ready", data: loaded.data as T };
}
