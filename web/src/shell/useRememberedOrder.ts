import { useState } from "react";
import type { Route } from "../routing/routes";

/** The last job order looked at, so Parser, Agent run and Shortlist follow it. */
export function useRememberedOrder(route: Route): string | null {
  const [remembered, setRemembered] = useState<string | null>(null);
  const named = "reference" in route ? route.reference : null;
  if (named && named !== remembered) setRemembered(named);
  return named ?? remembered;
}
