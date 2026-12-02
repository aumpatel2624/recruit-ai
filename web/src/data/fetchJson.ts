/** Fetch one of the built data files, once per page visit. */
const cache = new Map<string, Promise<unknown>>();

export function dataUrl(path: string): string {
  return `${import.meta.env.BASE_URL}data/${path}`;
}

export function fetchJson<T>(path: string): Promise<T> {
  let pending = cache.get(path);
  if (!pending) {
    pending = fetch(dataUrl(path)).then((response) => {
      if (!response.ok) throw new Error(`${path} answered ${response.status}`);
      return response.json();
    });
    pending.catch(() => cache.delete(path)); // a failed load may be retried
    cache.set(path, pending);
  }
  return pending as Promise<T>;
}

export function clearJsonCache(): void {
  cache.clear();
}
