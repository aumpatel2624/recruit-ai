import type { ExternalSearch } from "../data/types/matchingRun";
import { plainValue } from "../format/formatValues";
import { CopyButton } from "./CopyButton";
import { Facts } from "./Facts";

/** The searches written for the recruiter to run by hand. Nothing is sent or scraped. */
export function ExternalSearchStrings({ search }: { search: ExternalSearch }) {
  const { naukri, linkedin } = search;
  return (
    <div className="external">
      <div>
        <div className="external-head"><h4>Naukri keywords</h4><CopyButton text={naukri.keywords} what="Naukri keywords" /></div>
        <code className="search-string">{naukri.keywords}</code>
        <Facts facts={[
          ["Optional keywords", plainValue(naukri.optional_keywords)],
          ["Experience, years", `${plainValue(naukri.experience_min_years)} to ${plainValue(naukri.experience_max_years)}`],
          ["Locations", plainValue(naukri.locations)],
          ["Notice at most, days", plainValue(naukri.max_notice_days)],
          ["Annual pay at most, LPA", plainValue(naukri.annual_ctc_max_lpa)],
        ]} />
      </div>
      <div>
        <div className="external-head"><h4>LinkedIn boolean search</h4><CopyButton text={linkedin.boolean} what="LinkedIn search" /></div>
        <code className="search-string">{linkedin.boolean}</code>
        <Facts facts={[["Location filter", plainValue(linkedin.location_filter)], ["Written by", search.written_by]]} />
      </div>
    </div>
  );
}
