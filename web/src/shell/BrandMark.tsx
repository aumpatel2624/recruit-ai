/** The product's mark: a funnel of three narrowing bars, as a pipeline narrows a pool. */
export function BrandMark() {
  return (
    <a className="brand" href="#/inbox">
      <svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
        <rect width="24" height="24" rx="6" fill="var(--accent)" />
        <path d="M5 7h14M8 12h8M10.5 17h3" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" />
      </svg>
      <span>recruit-ai</span>
    </a>
  );
}
