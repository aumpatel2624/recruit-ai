# Code map

Each module holds one piece of logic. Packages follow the pipeline:

`synth` → `parser` → `ingest` → `search` → `match`, with `evaluation` measuring all of them.

The commands are `python -m recruit_ai.<package>` (`__main__.py` in each stage),
`python -m recruit_ai.synth.safety` and
`python -m recruit_ai.evaluation.{parser_accuracy,ingest_accuracy,match_accuracy}`.
Only `synth` and `evaluation` know the answer key. The web UI and its data build are listed
[at the end](#web-ui-data-build-webdata_build).

## Shared by several stages (`recruit_ai/`)

| Module | Logic |
| --- | --- |
| `project_paths.py` | Where inputs and outputs live in the repository |
| `typed_field.py` | A value read from a source, with its status and origin |
| `call_timing.py` | Time one call |
| `claude_sdk/credentials.py` | Read the Claude credential from the environment and scrub it from messages |
| `claude_sdk/structured_request.py` | One structured-output request through the Claude Agent SDK, and token counts |
| `claude_sdk/answer_cache.py` | Model answers cached on disk |
| `claude_sdk/json_schema.py` | Helpers for the JSON schema of an answer |
| `tracing/trace_events.py` | Trace events and their schema version |
| `tracing/trace_file.py` | A trace appended to a file |
| `vocabulary/skill_aliases.py` | Skill names and their other wordings |
| `vocabulary/city_aliases.py` | City names and their other wordings |
| `vocabulary/alias_lookup.py` | Turn an alias table into a lookup |

## Synthetic data (`recruit_ai/synth/`)

| Module | Logic |
| --- | --- |
| `__main__.py` | Generator command |
| `dataset_generation.py` | Build the whole dataset from a seed |
| `reference_date.py` | The day the dataset is dated from |
| `skill_vocabulary.py` | Skills and the wordings resumes and orders use |
| `role_vocabulary.py` | Role families, titles, skills, pay and seniority |
| `city_and_notice_vocabulary.py` | Cities, notice periods and their weights |
| `candidate_vocabulary.py` | Invented names, employers, universities, degrees and certifications |
| `firm_vocabulary.py` | Invented clients and staffing firm |
| `hiring_terms.py` | Typical pay and an order's notice limit |
| `job_order_generation.py` | True requirements of every job order |
| `fit_labelling.py` | The rule that labels each candidate and order pair |
| `employment_history.py` | A candidate's dated jobs |
| `person_generation.py` | One candidate, optionally built to fit or narrowly miss an order |
| `candidate_profile_set.py` | All candidate profiles, including the messy ones and near duplicates |
| `job_order_rendering.py` | Pick the renderer for a job-order source file |
| `job_order_wording.py` | Wording shared by job-order documents |
| `email_job_order_rendering.py` | Forwarded emails with Word job descriptions |
| `excel_job_order_rendering.py` | Excel trackers and requisition forms |
| `vms_job_order_rendering.py` | VMS exports, JSON and CSV |
| `resume_rendering.py` | Choose a resume's format and layout, and render it |
| `resume_layouts.py` | Layout names |
| `resume_content.py` | Resume wording: header and sections |
| `text_resume_rendering.py` | Plain-text resumes |
| `docx_resume_rendering.py` | Word resumes |
| `pdf_resume_rendering.py` | PDF resumes |
| `ocr_noise.py` | OCR-like errors for scan-style resumes |
| `reproducible_office_bytes.py` | Word and Excel bytes without wall-clock timestamps |
| `jsonl_files.py` | Write dataset files; read and write JSON lines |
| `safety.py` | Safety-check command and directory scan |
| `readable_file_text.py` | All readable text of a scanned file |
| `contact_data_findings.py` | Detect real-looking contact data and denylisted names |

## Job-order parser (`recruit_ai/parser/`)

| Module | Logic |
| --- | --- |
| `__main__.py` | Parser command |
| `directory_parsing.py` | Read every source file and collect orders, queue and trace |
| `email_orders.py` | Orders from one email and its attachments |
| `email_chain_text.py` | Unwrap a forwarded chain, drop noise, split roles |
| `job_description_docx.py` | Read a Word job description |
| `excel_orders.py` | Orders from Excel trackers and forms |
| `vms_orders.py` | Orders from VMS exports |
| `value_conversions.py` | Numbers, budgets, experience bands, flags, priority and dates |
| `joining_terms.py` | Immediate joiner, close-within and maximum-notice sentences |
| `field_builders.py` | Skill, city, work-mode and date fields |
| `order_assembly.py` | Derived fields and queue flags of an order |
| `job_order_record.py` | The typed job-order record |
| `priority_queue.py` | Queue order |
| `parsed_output_files.py` | Write orders, queue and trace |

## Resume ingestion (`recruit_ai/ingest/`)

| Module | Logic |
| --- | --- |
| `__main__.py` | Ingestion command |
| `ingestion_run.py` | One run over files or folders, with optional rebuild |
| `resume_ingestor.py` | Process one resume from text to saved record |
| `resume_text.py` | Text from PDF, DOCX and TXT |
| `resume_sections.py` | Split text into header and headed sections |
| `extractors/extractor_selection.py` | Choose the extraction backend |
| `extractors/extractor_interface.py` | What a backend receives and returns |
| `extractors/rule_extractor.py` | Rule-based profile extraction |
| `extractors/labelled_lines.py` | "Label: value" lines |
| `extractors/job_history_lines.py` | Dated jobs from the experience section |
| `extractors/claude_extractor.py` | Claude extraction: cache, fallback and merge |
| `extractors/claude_extraction_prompt.py` | Prompt, answer schema and request |
| `candidate_profile.py` | The typed candidate profile |
| `experience_years.py` | Experience from the stated total and dated history; reference date |
| `skill_detection.py` | Skills in lists and prose |
| `contact_details.py` | Find email, phone and name |
| `contact_redaction.py` | Remove contact details before indexing or sending |
| `duplicate_detection.py` | Decide whether two records are one person |
| `duplicate_index.py` | Find earlier records of the same person |
| `search_chunks.py` | Chunks of a profile and resume for indexing |
| `text_embedding.py` | Local embedders |
| `order_fit_checks.py` | Skills, experience, location, notice and budget checks |
| `candidate_ranking.py` | Verdict, score and sort order against parsed orders |
| `candidate_database.py` | SQLite database with full-text index and vectors |

## Search (`recruit_ai/search/`)

| Module | Logic |
| --- | --- |
| `__main__.py` | Search command |
| `hybrid_search.py` | Keyword and embedding retrieval, fused by reciprocal rank |
| `keyword_query.py` | Free text to a full-text expression |
| `search_filters.py` | Structured filters |
| `order_shortlist.py` | Saved shortlist of a job order |
| `person_results.py` | Result rows, one per person |
| `result_lines.py` | Terminal formatting of a result |

## Matching (`recruit_ai/match/`)

| Module | Logic |
| --- | --- |
| `__main__.py` | `run`, `show`, `decide` and `forward` commands |
| `matching_run.py` | A run over the queue, with its output files and summary |
| `order_matching.py` | The query, score and retry loop for one order |
| `candidate_pool.py` | The database in memory, and retrieval of one search plan |
| `order_queue.py` | Load and select parsed orders in queue order |
| `role_brief.py` | The part of an order matching uses |
| `skill_evidence.py` | Evidence for each must-have skill |
| `qualification_rule.py` | Target, qualification and why a round fell short |
| `external_search_strings.py` | Naukri and LinkedIn strings, and checks on them |
| `run_files.py` | File names of a run; read its results |
| `recruiter_decisions.py` | Record decisions and report their state |
| `shortlist_forwarding.py` | Release only accepted candidates |
| `shortlist_display.py` | Print one order's shortlist |
| `backends/matcher_selection.py` | Choose the matching backend |
| `backends/matcher_interface.py` | Search plan, candidate and backend interface |
| `backends/rule_matcher.py` | Offline rule backend |
| `backends/rule_search_ladder.py` | Its fixed sequence of searches |
| `backends/rule_scoring.py` | Its score, reasons and gaps |
| `backends/claude_matcher.py` | Claude backend: requests, cache, fallback and statistics |
| `backends/claude_matching_prompts.py` | Its prompts and answer schemas |
| `backends/claude_candidate_view.py` | What is sent about a candidate |
| `backends/claude_answer_checks.py` | Bounds and types of the answered search plan |

## Evaluation (`recruit_ai/evaluation/`)

| Module | Logic |
| --- | --- |
| `__main__.py` | Evaluation command |
| `full_evaluation.py` | One evaluation of the whole pipeline, as data |
| `scratch_pipeline_build.py` | Fresh parse and database in a temporary directory, timed |
| `parser_accuracy.py` | Per-field parser accuracy, and its command |
| `parser_report_data.py` | Parser results for the report, by writing style |
| `ingest_accuracy.py` | Ingestion measurement command and printout |
| `extraction_accuracy.py` | Per-field extraction accuracy |
| `duplicate_accuracy.py` | De-duplication precision and recall |
| `saved_ranking_accuracy.py` | Matches saved at ingestion against the labels |
| `skill_query_retrieval.py` | Search precision for queries made of skill names |
| `shortlist_size.py` | Rows counted by the ingestion measurements |
| `query_retrieval.py` | Hand-written search queries in each mode |
| `match_accuracy.py` | A matching run against the labels, and its command |
| `job_order_matching.py` | Match orders for the evaluation, with baselines and loop totals |
| `ranking_scores.py` | Score ranked lists and total them |
| `ranking_metrics.py` | Pure metrics: ranks, percentiles, bootstrap differences |
| `true_fit_labels.py` | Saved or derived true fit labels |
| `truth_order_records.py` | Join parsed and true orders; a true order as matcher input |
| `claude_matching_trial.py` | The optional Claude run on at most three orders |
| `claude_extraction_trial.py` | The optional Claude extraction of at most twenty resumes, beside the rules |
| `claude_matching_comparison.py` | Where the two matching backends disagree, against the true labels |
| `claude_model_calls.py` | Calls, latency and failures read from a Claude run's trace |
| `rounded_numbers.py` | Cut the floats of committed output to fixed decimals |
| `offline_model_usage.py` | Usage figures of the offline backend |
| `report/report_document.py` | The whole Markdown report |
| `report/report_files.py` | Write JSON, Markdown and the README summary |
| `report/readme_summary.py` | The summary between the README markers |
| `report/headline_markdown.py` | Headline tables and lines |
| `report/matching_markdown.py` | Matching section |
| `report/search_markdown.py` | Search section |
| `report/parsing_markdown.py` | Parser section |
| `report/ingestion_markdown.py` | Ingestion section |
| `report/usage_markdown.py` | Latency and cost section of the offline pipeline |
| `report/claude_markdown.py` | Claude section: extraction and matching beside the rules |
| `report/markdown_cells.py` | Format values and tables |

## Web UI data build (`web/data_build/`)

A Python package that reuses the pipeline unchanged and writes the JSON the UI loads into
`web/public/data/` (not committed). It never opens the answer key.

| Module | Logic |
| --- | --- |
| `__main__.py` | Data build command |
| `web_data.py` | Build every data file, replacing only an earlier build |
| `repository_paths.py` | Which committed files are read, and where the data is written |
| `json_files.py` | Read JSON and JSON lines; write compact JSON |
| `order_references.py` | The short job-order reference used in addresses and file names |
| `source_documents.py` | A job-order source file as readable text and table blocks |
| `job_order_pages.py` | The inbox list and one page of source, record and parser steps per order |
| `matching_runs.py` | One file per order and run: the offline run and the recorded Claude runs |
| `ingestion_replay.py` | Re-run offline ingestion in a temporary directory, for its steps and duplicates |
| `ingestion_pages.py` | Ingestion totals, resume rows, resume pages and duplicate groups |
| `extraction_comparison.py` | The resumes both extraction backends read, from the committed traces |

## Web UI (`web/`)

React and TypeScript, built by Vite into static files. `npm run check` in `web/` builds the data,
type-checks, tests, builds and checks the bundle. `.github/workflows/pages.yml` runs it and deploys
`web/dist` to GitHub Pages from `main`.

| File | Logic |
| --- | --- |
| `vite.config.ts` | Base path `/recruit-ai/` and test setup |
| `scripts/build-data.mjs` | Run the Python data build with the repository's interpreter |
| `scripts/check-build.mjs` | Fail on an oversized bundle, a shipped answer-key file or a wrong base path |
| `index.html`, `public/favicon.svg` | The page shell and its icon |

### Entry, routing, data and formatting (`web/src/`)

| Module | Logic |
| --- | --- |
| `main.tsx` | Mount the app, load fonts and styles |
| `App.tsx` | Route to shell and screen |
| `routing/routes.ts` | Parse and write hash routes, which survive a reload on a static host |
| `routing/useHashRoute.ts` | The current route as React state |
| `data/fetchJson.ts` | Fetch a built data file once per visit |
| `data/useJsonData.ts` | Loading, error with retry, and ready states of a data file |
| `data/types/trace.ts` | Trace events, typed fields and model usage |
| `data/types/jobOrder.ts` | Inbox rows and job-order pages |
| `data/types/matchingRun.ts` | Matching results, shortlists and run pages |
| `data/types/ingestion.ts` | Ingestion summary, resume pages and extraction comparison |
| `data/types/evaluation.ts` | The parts of the evaluation report the dashboard reads |
| `format/formatValues.ts` | Counts, percentages, money, durations and trace values as text |
| `format/fieldLabels.ts` | Words for the pipeline's field names and origins |
| `format/tracedText.ts` | Mark a text the pipeline cut short |

### Shell and shared components

| Module | Logic |
| --- | --- |
| `shell/AppShell.tsx` | Frame, header, phone menu and the screen area |
| `shell/PageForRoute.tsx` | Which screen a route shows |
| `shell/SidebarNav.tsx` | Navigation, following the last order looked at |
| `shell/navigationItems.ts` | Navigation groups and entries |
| `shell/NavigationIcon.tsx`, `shell/BrandMark.tsx` | Line icons and the product mark |
| `shell/repositoryUrl.ts` | Address of the source code |
| `shell/useRememberedOrder.ts` | The job order that Parser, Agent run and Shortlist follow |
| `shell/useRouteFocus.ts` | Scroll to top and move focus on a change of screen |
| `shared/PageHeader.tsx` | The screen's heading, finding and actions |
| `shared/Panel.tsx`, `shared/Pill.tsx` | A titled block; a state label |
| `shared/DataState.tsx` | Loading and error states around a data file |
| `shared/OrderScreen.tsx` | Resolve the job order a route names |
| `shared/OrderPicker.tsx` | Switch job order, in queue order |
| `shared/StatStrip.tsx`, `shared/Facts.tsx` | Headline figures; label and value pairs |
| `shared/ShareBar.tsx` | A share of a whole as a bar with its figure |
| `shared/LinkTabs.tsx`, `shared/FilterChips.tsx` | Tabs that are links; one-of-many filters |
| `shared/Checks.tsx`, `shared/EvidenceList.tsx` | Requirement verdicts; evidence per must-have skill |
| `shared/ExternalSearchStrings.tsx`, `shared/CopyButton.tsx` | Search strings to run by hand, with copy |
| `shared/TraceSteps.tsx` | The traced steps of one file |
| `shared/useDocumentTitle.ts` | Browser tab title |

### Screens (`web/src/features/`)

| Module | Logic |
| --- | --- |
| `inbox/InboxPage.tsx` | Job-order inbox: totals, filters, search and queue |
| `inbox/InboxTable.tsx` | The queue as a table, stacked on phones |
| `inbox/ParseStatus.tsx`, `inbox/MatchStatus.tsx` | Fields found; state of the shortlist |
| `inbox/inboxFilters.ts`, `inbox/inboxTotals.ts` | Which orders a filter keeps; headline counts |
| `parser/ParserPage.tsx` | Source beside the structured record, and parser steps |
| `parser/SourceViewer.tsx`, `parser/SourceTable.tsx` | Raw text blocks; spreadsheet-like sources |
| `parser/Highlighted.tsx`, `parser/rawTerms.ts` | Mark the wording a field was read from |
| `parser/ownLine.ts` | Which column of a CSV export is this order |
| `parser/ParsedRecord.tsx` | Every field, parsed or not found |
| `run/RunPage.tsx` | Agent run: totals, funnel, comparison and replay |
| `run/RunTabs.tsx`, `run/runNames.ts` | Switch between recorded runs |
| `run/buildTimeline.ts` | Group a flat trace into the stages of the loop |
| `run/useReplay.ts`, `run/ReplayControls.tsx` | Reveal the stages one at a time |
| `run/TimelineStage.tsx`, `run/stageTitles.ts` | One stage and its heading |
| `run/steps/BriefStep.tsx`, `PlanStep.tsx`, `RetrieveStep.tsx` | Role brief; queries and filters; retrieval counts |
| `run/steps/GateStep.tsx`, `ScoreStep.tsx`, `ScoredCandidate.tsx` | Evidence gate; scores; one scored person |
| `run/steps/JudgeStep.tsx`, `OutcomeStep.tsx` | Quality check and retry; external searches and outcome |
| `run/filterSummary.ts`, `run/ModelCallNote.tsx` | Search filters as text; tokens, cost and time of model calls |
| `run/summarizeRun.ts`, `run/RunTotalsStrip.tsx` | Totals of a run, counted from its trace |
| `run/candidateFates.ts`, `run/CandidateFunnel.tsx` | One square per retrieved person, by how far they got |
| `run/BackendComparison.tsx`, `run/comparisonRows.ts` | Offline rules beside Claude on one order |
| `run/RankComparison.tsx`, `run/TruthNote.tsx` | The two shortlists by rank; what the true labels say |
| `shortlist/ShortlistPage.tsx`, `shortlist/ShortlistCandidate.tsx` | The shortlist with reasons, gaps and evidence |
| `shortlist/candidateFacts.ts` | The facts line of a candidate |
| `shortlist/DecisionButtons.tsx`, `shortlist/useRecruiterDecisions.ts` | Accept or reject |
| `shortlist/decisionStore.ts` | Decisions kept in browser storage only |
| `ingestion/IngestionPage.tsx`, `ingestion/IngestionStages.tsx` | Ingestion screen and its step counts |
| `ingestion/DuplicateGroups.tsx`, `ingestion/ProfileTable.tsx` | People registered twice, records side by side |
| `ingestion/profileDifferences.ts`, `ingestion/profileFields.ts` | Which fields differ; which are shown |
| `ingestion/ExtractionComparisonView.tsx` | Rules beside Claude on the same resumes |
| `ingestion/ResumeTable.tsx`, `ingestion/resumeFilters.ts` | All resumes with filters and search |
| `ingestion/ResumePageView.tsx` | One resume: text, extracted profile and steps |
| `evaluation/EvaluationPage.tsx`, `evaluation/FailureSummary.tsx` | Evaluation dashboard, weak results first |
| `evaluation/headToHead.ts` | Each weak result paired with the strong figure beside it |
| `evaluation/MatchingResults.tsx`, `ParserResults.tsx` | Matching and parser sections |
| `evaluation/SearchResults.tsx`, `QueryTable.tsx`, `searchModes.ts` | Search section, per query, and mode names |
| `evaluation/ClaudeResults.tsx`, `IngestionAccuracy.tsx`, `Caveats.tsx` | Claude run, ingestion accuracy and limits |
| `evaluation/DataTable.tsx` | A table of figures |
| `about/AboutPage.tsx`, `about/ArchitectureDiagram.tsx` | About screen and diagram |
| `about/architecture.ts`, `about/tradeOffs.ts` | Diagram stages; trade-offs |

### Styles (`web/src/styles/`)

| File | Logic |
| --- | --- |
| `index.css` | Imports the files below |
| `tokens.css`, `base.css` | Colours, type and spacing; element defaults |
| `shell.css` | Frame, sidebar and page header |
| `controls.css`, `blocks.css`, `tables.css` | Buttons and inputs; panels and strips; tables |
| `inbox.css`, `record.css`, `run.css`, `shortlist.css`, `ingestion.css`, `evaluation.css`, `about.css` | One screen each (`record.css`: source and structured record) |

## Tests

| File | Covers |
| --- | --- |
| `tests/test_*.py` | The pipeline, by package; `test_web_data.py` the web data build |
| `web/tests/routes.test.ts` | Hash routes |
| `web/tests/runTrace.test.ts` | Timeline, totals and candidate fates, on built runs |
| `web/tests/decisionStore.test.ts` | Browser-only recruiter decisions |
| `web/tests/evaluationAndFilters.test.ts` | Weak and strong pairs, inbox filters, source marking |
| `web/tests/app.test.tsx` | Every screen renders from the built data |
| `web/tests/support/builtData.ts` | Serve the built data files to tests |
