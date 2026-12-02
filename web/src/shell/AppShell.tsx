import { useState, type ReactNode } from "react";
import type { Route } from "../routing/routes";
import { BrandMark } from "./BrandMark";
import { SidebarNav } from "./SidebarNav";
import { useRememberedOrder } from "./useRememberedOrder";
import { useRouteFocus } from "./useRouteFocus";

/** The tinted frame (navigation and scope) around the white sheet that holds a screen. */
export function AppShell({ route, children }: { route: Route; children: ReactNode }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const reference = useRememberedOrder(route);
  const sheet = useRouteFocus(route);
  return (
    <div className="app">
      <a className="skip-link" href="#content" onClick={(e) => { e.preventDefault(); sheet.current?.focus(); }}>
        Skip to the screen
      </a>
      <header className="frame-top">
        <BrandMark />
        <p className="scope">
          Fictional staffing firm <span aria-hidden="true">/</span> synthetic data, replayed
        </p>
        <button type="button" className="button menu-button" aria-expanded={menuOpen} aria-controls="screens-menu" onClick={() => setMenuOpen((open) => !open)}>
          {menuOpen ? "Close" : "Menu"}
        </button>
      </header>
      <div id="screens-menu" className={`sidebar ${menuOpen ? "sidebar-open" : ""}`}>
        <SidebarNav route={route} reference={reference} onNavigate={() => setMenuOpen(false)} />
      </div>
      <main id="content" className="sheet" ref={sheet} tabIndex={-1}>
        {children}
      </main>
    </div>
  );
}
