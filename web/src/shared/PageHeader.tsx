import type { ReactNode } from "react";
import { useDocumentTitle } from "./useDocumentTitle";

/** The page's one h1, the finding under it and the actions of the screen. */
export function PageHeader({ title, finding, actions }: { title: string; finding?: ReactNode; actions?: ReactNode }) {
  useDocumentTitle(title);
  return (
    <header className="page-header">
      <div className="page-header-words">
        <h1 tabIndex={-1}>{title}</h1>
        {finding && <p className="page-finding">{finding}</p>}
      </div>
      {actions && <div className="page-actions">{actions}</div>}
    </header>
  );
}
