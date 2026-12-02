import { useState } from "react";
import type { ResumeRow } from "../../data/types/ingestion";
import { labelInSentence } from "../../format/fieldLabels";
import { plainValue } from "../../format/formatValues";
import { hrefFor } from "../../routing/routes";
import { FilterChips } from "../../shared/FilterChips";
import { resumeFilters, searchResumes, type ResumeFilter } from "./resumeFilters";

const PAGE = 25;

export function ResumeTable({ rows }: { rows: ResumeRow[] }) {
  const [filter, setFilter] = useState<ResumeFilter>("all");
  const [query, setQuery] = useState("");
  const [limit, setLimit] = useState(PAGE);
  const filters = resumeFilters(rows);
  const matching = searchResumes(rows.filter(filters.find((f) => f.key === filter)!.keep), query);
  return (
    <>
      <div className="toolbar">
        <FilterChips label="Show" selected={filter} onSelect={(key) => { setFilter(key); setLimit(PAGE); }} options={filters.map((f) => ({ key: f.key, label: f.label, count: rows.filter(f.keep).length }))} />
        <input type="search" name="resume-search" className="search" placeholder="Search id, headline or city" aria-label="Search resumes" value={query} onChange={(e) => { setQuery(e.target.value); setLimit(PAGE); }} />
      </div>
      {matching.length === 0 ? (
        <p className="empty">No resume matches this filter and search.</p>
      ) : (
        <table className="table stacked">
          <thead>
            <tr><th scope="col">Resume</th><th scope="col">City</th><th scope="col" className="num">Experience</th><th scope="col" className="num">Skills</th><th scope="col">Not found</th></tr>
          </thead>
          <tbody>
            {matching.slice(0, limit).map((r) => (
              <tr key={r.id}>
                <td className="cell-identity">
                  <a className="row-title" href={hrefFor("ingestion", r.id)}>{r.headline ?? "No headline"}</a>
                  <span className="row-sub mono">{r.file}</span>
                  {r.warnings.map((w) => <span className="row-sub warning-text" key={w}>{w}</span>)}
                </td>
                <td data-label="City">{plainValue(r.city)}</td>
                <td data-label="Experience, years" className="num">{plainValue(r.experience)}</td>
                <td data-label="Skills" className="num">{r.skills}</td>
                <td data-label="Not found" className="muted">{r.not_found.length ? r.not_found.map(labelInSentence).join("; ") : "–"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="result-count" role="status">Showing {Math.min(limit, matching.length)} of {matching.length}</p>
      {matching.length > limit && <button type="button" className="button" onClick={() => setLimit(limit + PAGE * 3)}>Show more</button>}
    </>
  );
}
