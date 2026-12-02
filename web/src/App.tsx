import { PageForRoute } from "./shell/PageForRoute";
import { AppShell } from "./shell/AppShell";
import { useHashRoute } from "./routing/useHashRoute";

export function App() {
  const route = useHashRoute();
  return (
    <AppShell route={route}>
      <PageForRoute route={route} />
    </AppShell>
  );
}
