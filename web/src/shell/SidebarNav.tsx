import { hrefFor, type Route } from "../routing/routes";
import { NAVIGATION } from "./navigationItems";
import { NavigationIcon } from "./NavigationIcon";
import { REPOSITORY_URL } from "./repositoryUrl";

export function SidebarNav({ route, reference, onNavigate }: { route: Route; reference: string | null; onNavigate: () => void }) {
  return (
    <nav className="sidebar-nav" aria-label="Screens">
      {NAVIGATION.map(({ group, items }) => (
        <div key={group} className="nav-group">
          <p className="nav-group-label">{group}</p>
          <ul>
            {items.map((item) => (
              <li key={item.page}>
                <a className="nav-item" href={hrefFor(item.page, item.perOrder ? reference : null)} aria-current={route.page === item.page ? "page" : undefined} onClick={onNavigate}>
                  <NavigationIcon page={item.page} />
                  {item.label}
                </a>
              </li>
            ))}
          </ul>
        </div>
      ))}
      <div className="nav-foot">
        <p>A replay of committed runs. All people, clients and orders are invented.</p>
        <a href={REPOSITORY_URL}>Source on GitHub</a>
      </div>
    </nav>
  );
}
