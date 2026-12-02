import { useEffect, useRef } from "react";
import type { Route } from "../routing/routes";

/** On a change of screen, start at the top and move focus into the screen. */
export function useRouteFocus(route: Route) {
  const sheet = useRef<HTMLElement>(null);
  const first = useRef(true);
  const key = `${route.page}/${"reference" in route ? route.reference : ""}/${"resume" in route ? route.resume : ""}`;
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    sheet.current?.focus({ preventScroll: true });
    window.scrollTo?.(0, 0);
  }, [key]);
  return sheet;
}
