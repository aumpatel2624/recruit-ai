# recruit-ai

An AI recruitment pipeline for a fictional staffing firm, built as a portfolio project: job orders
arrive by email, Excel sheet or vendor-management-system (VMS) export, a parser structures them,
candidates are retrieved from a resume pool, and a recruiter reviews a ranked shortlist.

**Current state:** the synthetic dataset with its seeded generator, the rule-based job-order parser,
resume ingestion with de-duplication, ranking and search, the query-score-retry matching loop with a
recruiter decision gate, and an evaluation report with a hand-written held-out set. The UI is not
built yet.

## Evaluation

<!-- evaluation:start -->
Run of 2026-12-02, offline rule backend, 600 synthetic resumes. The held-out set (16 job orders, 32 search queries) was written by hand and never tuned against; its author had read parts of the code, and all of it is synthetic.

| Job orders | n | Recall@20 | First strong: median rank where found / MRR | No strong in top 20 | Top-10 rows strong | Strong in top 10, of those that could fit | Top-10 rows strong or partial | Loop retries | Matching time (p50) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| synthetic orders (same author as the rules) | 42 | 98.6% | 1 / 1.00 | 0 of 42 | 270/406 (66.5%) | 270/274 (98.5%) | 401/406 (98.8%) | 3 on 1 of 42 | 457 ms |
| held-out orders, parsed by the pipeline | 16 | 9.1% | 1 / 0.09 | 10 of 11 | 4/10 (40.0%) | 4/26 (15.4%) | 7/10 (70.0%) | 6 on 2 of 3 | 697 ms |
| held-out orders, requirements typed in by hand | 16 | 100.0% | 1 / 1.00 | 0 of 11 | 26/149 (17.4%) | 26/26 (100.0%) | 91/149 (61.1%) | 24 on 8 of 16 | 615 ms |

Read the recall figures narrowly: the matching checks use the thresholds of the rule that labels who is strong, so they do not test hiring judgement, and the typed-requirements row rests on only 26 strong people.

Parser, synthetic: 42 of 42 orders found, 645/645 (100.0%) of stated values read correctly; held-out: 6 of 16 orders found, 55/242 (22.7%) of stated values read correctly.

Search on the held-out queries, `fastembed` embeddings:

| Mode | Precision@10 | Same role family@10 | Recall@20 | Capped recall@20 | MRR | Nothing relevant in top 10 |
| --- | --- | --- | --- | --- | --- | --- |
| hybrid (default) | 0.550 | 0.562 | 0.180 | 0.523 | 0.679 | 6 of 32 |
| keywords only | 0.222 | 0.244 | 0.077 | 0.215 | 0.275 | 22 of 32 |
| embeddings only | 0.594 | 0.619 | 0.202 | 0.569 | 0.727 | 5 of 32 |

Precision@10 on the 24 paraphrased queries: hybrid (default) 0.458, keywords only 0.100, embeddings only 0.562. Hybrid minus embeddings only is -0.104 (95% bootstrap interval -0.217 to -0.013).

Offline backend: 0 model calls, 0 tokens, $0.00, because no language model is called. Claude backend, live run of 2026-12-02: matching (measured) 3 orders, 6 calls, 21606 input and 5579 output tokens, $0.2578; extraction (measured) 20 resumes, 20 calls, 37625 input and 8934 output tokens, $0.1602. Costs are the SDK's estimate, not a bill.

Full report, failures included: [docs/evaluation.md](docs/evaluation.md). The same numbers as JSON: `data/evaluation/report.json`.
<!-- evaluation:end -->

## Privacy statement

All data in this repository is synthetic. It is produced by a deterministic script from hand-written
vocabulary lists, with no model calls and no network access. No real resume, job order or email was
read, copied or paraphrased. Candidates, employers, universities, client companies and the staffing
firm are invented; any resemblance to a real person or organisation is coincidental. Email addresses
use only the reserved `example.com` / `example.org` domains. Phone numbers use the `00000 xxxxx`
range, which cannot be a real Indian mobile number. City names and technology product names
(Snowflake, Salesforce, Veeva Vault and so on) are real and used only as ordinary labels.

## Regenerate

Python 3.12.

```sh
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m recruit_ai.synth --seed 42      # rebuilds data/synthetic/
python -m recruit_ai.synth.safety         # contact-detail and name check
python -m recruit_ai.parser               # parses job orders into data/parsed/
python -m recruit_ai.ingest --rebuild     # builds the candidate database in data/index/
python -m recruit_ai.search "devops engineer with kubernetes" --city Hyderabad
python -m recruit_ai.match run             # shortlists into data/match/rules/
python -m recruit_ai.evaluation            # rewrites the evaluation report
pytest
```

`--out DIR` writes elsewhere. A rebuild deletes and recreates `resumes/` and `job_orders/` in the
output directory. The same seed with the pinned library versions gives byte-identical files; a
different zlib build may compress PDF, DOCX and XLSX files differently.

### Safety check

The check fails on any email or URL outside the reserved example domains, and on any number of ten or
more digits outside the fake phone range. It reads text inside PDF, DOCX, XLSX and email
attachments, and fails on file types it cannot read.

It can also reject specific names. List them one per line in a file **kept outside the repository**
and point to it:

```sh
RECRUIT_AI_DENYLIST=/path/to/denylist.txt python -m recruit_ai.synth.safety
```

When the variable is unset, that part is skipped and the command says so.

## Claude credentials

The default backends need no credential. The Claude backends read one from the environment.

The repository owner runs them locally with an OAuth token:

```sh
claude setup-token                    # creates the token
export CLAUDE_CODE_OAUTH_TOKEN=...    # the token it printed
```

Everyone else should use their own API key, as Anthropic directs developers building products to
API keys:

```sh
export ANTHROPIC_API_KEY=...
```

## Layout

Every module and its logic is listed in [docs/code-map.md](docs/code-map.md).

```
recruit_ai/synth/        generator and safety check
recruit_ai/parser/       rule-based job-order parser
recruit_ai/ingest/       resume ingestion, de-duplication, database and ranking
recruit_ai/search/       search over the candidate database
recruit_ai/match/        matching loop and recruiter decisions
recruit_ai/claude_sdk/   Claude credential, Agent SDK request and answer cache
recruit_ai/tracing/      the trace each stage writes
recruit_ai/vocabulary/   skill and city aliases
recruit_ai/evaluation/   evaluation report and accuracy scripts; these read the answer key
data/parsed/             parser output: orders, queue and trace
data/match/rules/        one committed matching run: results, trace and summary
data/evaluation/         the evaluation report as JSON
data/heldout/            hand-written job orders, their truth and search queries
data/synthetic/
  resumes/               600 resumes (PDF, DOCX, TXT)             pipeline input
  job_orders/email/      12 forwarded .eml chains, JD attached    pipeline input
  job_orders/excel/      5 workbooks (trackers and forms)         pipeline input
  job_orders/vms/        4 VMS exports (JSON and CSV)             pipeline input
  profiles.jsonl         true profile of each candidate           evaluation only
  job_profiles.jsonl     true requirements of each job order      evaluation only
  ground_truth.jsonl     fit label for every job/candidate pair   evaluation only
```

A pipeline must read only `resumes/` and `job_orders/`. The three JSONL files are the answer key.

### Resumes

Nine role families: AI/ML engineer, data engineer, DevOps, QA lead, Product Owner, Service Desk,
Veeva Vault, Snowflake and Salesforce. Layouts: `classic`, `skills_first`, `compact`, `sidebar`
(two columns) and `scan`. Skills are worded with aliases and abbreviations ("Kubernetes" / "K8s").
Cities, notice periods (0 to 90 days) and current and expected pay in LPA (lakh rupees per annum)
vary. Dates are relative to 30 November 2026.

75 of the 600 records (12.5%) are deliberately messy, tagged in `profiles.jsonl` under `messy`:

| Tag | Count | What it means |
| --- | --- | --- |
| `near_duplicate` | 30 | Same `person_id` as `duplicate_of`; name form, notice, expected pay, skills or contact differ |
| `missing_fields` | 18 | The resume leaves out the fields listed in `resume_omits`; the profile still holds them |
| `scan_layout` | 15 | Looks like an OCR'd scan: skewed, speckled, spaced headings, character errors in prose. It keeps a text layer; there are no image-only files |
| `odd_history` | 12 | `history_issue`: overlapping roles, a long gap, or a stated total that disagrees with the profile |

### Job orders

42 job orders (one per role) in 21 source files. Match them to files with `source_file` and
`client_ref`. Emails run client to account manager to recruiter, carry internal instruction lines,
signatures and a disclaimer, and some list several roles with a budget for each. Orders mix urgent
and normal priority, immediate-joiner, close-within-N-days and maximum-notice constraints.

## Job-order parser

```sh
python -m recruit_ai.parser                        # --input DIR, --out DIR
python -m recruit_ai.evaluation.parser_accuracy    # compares with job_profiles.jsonl
```

It uses fixed rules only: no model and no network. It reads `job_orders/` and never the answer key.
It writes typed records, a priority queue (VMS orders first) and a step-by-step trace to
`data/parsed/`. Record fields, queue order and trace schema are in [docs/parser.md](docs/parser.md).

### Accuracy on the synthetic set

42 true orders, 42 parsed, 42 matched on source file and reference, 0 extra.

| Field | All orders | Orders where the truth has a value |
|---|---|---|
| `client` | 42/42 (100.0%) | 42/42 (100.0%) |
| `client_ref` | 42/42 (100.0%) | 42/42 (100.0%) |
| `title` | 42/42 (100.0%) | 42/42 (100.0%) |
| `positions` | 42/42 (100.0%) | 42/42 (100.0%) |
| `must_have` | 42/42 (100.0%) | 42/42 (100.0%) |
| `good_to_have` | 42/42 (100.0%) | 42/42 (100.0%) |
| `min_experience_years` | 42/42 (100.0%) | 42/42 (100.0%) |
| `max_experience_years` | 42/42 (100.0%) | 42/42 (100.0%) |
| `city` | 42/42 (100.0%) | 42/42 (100.0%) |
| `work_mode` | 42/42 (100.0%) | 42/42 (100.0%) |
| `budget_max_lpa` | 42/42 (100.0%) | 42/42 (100.0%) |
| `immediate_joiner` | 42/42 (100.0%) | 42/42 (100.0%) |
| `close_within_days` | 42/42 (100.0%) | 9/9 (100.0%) |
| `max_notice_days` | 42/42 (100.0%) | 6/6 (100.0%) |
| `effective_notice_limit_days` | 42/42 (100.0%) | 42/42 (100.0%) |
| `stated_urgent` | 42/42 (100.0%) | 42/42 (100.0%) |
| `source_format` | 42/42 (100.0%) | 42/42 (100.0%) |

**Read these numbers narrowly.** The same project wrote the documents and the rules, and the rules
and skill aliases were written with the generator's templates and vocabulary in view. The scores show
that the parser covers the formats in this dataset; they say nothing about accuracy on real job
orders. For differently worded orders see [Evaluation](#evaluation). Specifically:

- A skill wording missing from `recruit_ai/vocabulary/skill_aliases.py` is kept as written, not normalised.
- Email roles must be numbered lines of the form `1) Title [Ref ABC-1]` with indented details.
- Joining constraints are recognised from a few sentence patterns. "Up to 90 days acceptable" is
  read as no maximum, because 90 days is the general ceiling.
- Skill lists in emails come only from the Word attachment. Other attachment types, scanned
  documents, HTML-only emails and prose-style requirements are not handled.

In the "All orders" column, a field absent from both the source and the truth counts as correct.

## Resume ingestion and search

```sh
python -m recruit_ai.ingest                         # data/synthetic/resumes, rule backend
python -m recruit_ai.ingest path/to/resume.pdf      # add one profile
python -m recruit_ai.search --order QUE-6279        # shortlist for a job order
python -m recruit_ai.evaluation.ingest_accuracy     # compares with the answer key
```

Every new profile is read (PDF, DOCX or TXT), structured, stripped of contact details,
de-duplicated against the people already stored, embedded locally, ranked against the parsed job
orders and saved to a SQLite database. Each step is written to a JSON-lines trace. The pipeline
reads `resumes/` and `data/parsed/`, never the answer key.

Extraction has two backends. The default uses fixed rules: no model, no network. `--extractor
claude` uses Claude Sonnet through the Claude Agent SDK with credentials from your environment (see
[Claude credentials](#claude-credentials)).
Details, search filters, de-duplication rules and the trace schema are in
[docs/ingest.md](docs/ingest.md).

**Checked once against the real model** (2 December 2026, `claude-sonnet-5-5`, the first 20 resume
files): all 20 answered, no fallback, 20 calls, 37,625 input and 8,934 output tokens, SDK-estimated
$0.16, 3.6 s per resume (p50). Against the true profiles Claude matched the rules on experience,
notice, current and expected pay, history and education. It was worse on two fields: skills 18 of 20
(rules 20) and headline 10 of 20 (rules 20). The headline line sits in the header block, which is
never sent, so the model took a summary sentence instead. Twenty generated resumes are too few to
say more, and the rules were written for these layouts. Details:
[docs/evaluation.md](docs/evaluation.md#claude-backend-measured).

### Measured on the synthetic set

Rule backend, 600 resumes, `BAAI/bge-small-en-v1.5` embeddings. A full ingest took 87 s on six CPU
cores with the model already downloaded (about 65 MB); peak memory was about 380 MB; the database
was 12 MB.

**Extraction.** Every field that a resume states was read correctly (experience within 0.15 years),
and no value was reported for an omitted field. That covers name, email, phone, headline, current
and preferred cities, relocation, skills, experience, notice period, current and expected pay, job
history and education, including the 75 deliberately messy records. Certifications are not scored.

**De-duplication**, over pairs of records; 30 pairs are truly the same person:

| Signal | Pairs found | Correct | Precision | Recall |
|---|---|---|---|---|
| all, as stored | 30 | 30 | 1.000 | 1.000 |
| shared email or phone only | 11 | 11 | 1.000 | 0.367 |
| name with history or education only | 30 | 30 | 1.000 | 1.000 |
| compatible name only (not used) | 44 | 30 | 0.682 | 1.000 |
| identical text only | 0 | 0 | - | 0.000 |

**Ranking.** Over 42 orders x 600 records, the saved verdict matched the pair label on 100.0% of
pairs after rounding; strong precision was 1.000 and recall 0.986. In the top-10 shortlists, 99.8%
of 417 rows were truly strong or partial fits, and 272 of a possible 274 truly strong rows appeared.

**Search.** Each order's title and skills as a free-text query, no filters; share of the top 10
whose true skills include every must-have:

| hybrid (default) | keywords only | embeddings only | random record |
|---|---|---|---|
| 0.895 | 0.924 | 0.798 | 0.073 |

**Read these numbers narrowly.**

- The same project wrote the generator and the extraction rules, and the rules were written with the
  templates and layouts in view. There is no held-out resume set. A perfect extraction score shows coverage
  of these layouts and says nothing about real resumes.
- Duplicates in this set keep an identical employment history, which makes them much easier to find
  than real re-registrations. Identical-file duplicates do not occur in it; only tests cover them.
- The ranker applies the same criteria and thresholds as the labelling rule. Ranking agreement
  therefore measures extraction accuracy, not whether these are good criteria for hiring. The recall
  gap comes from resumes that omit a field: the label knows the value and the pipeline does not.
- Keyword search beats the hybrid on this measure, which counts exact skill coverage for queries
  made of skill names. Paraphrased and vague queries are measured in [Evaluation](#evaluation).

## Matching loop

```sh
python -m recruit_ai.match run                         # whole queue, VMS orders first
python -m recruit_ai.match show --order BRI-7594
python -m recruit_ai.match decide --order BRI-7594 --candidate CAND-0115 --accept --by "your name"
python -m recruit_ai.match forward --order BRI-7594    # accepted candidates only
python -m recruit_ai.evaluation.match_accuracy         # compares with the answer key
```

For each job order the loop writes queries and filters, retrieves up to 50 people, scores only those
with evidence for every must-have skill, and judges the result: the target is 5 to 10 qualified
people (two per position). Below target it rewrites the search, for at most 4 rounds, then gives the
recruiter Naukri and LinkedIn search strings to run by hand. Nothing is scraped, and nobody leaves a
shortlist without a recorded accept. The rule, backends, trace and run files are in
[docs/match.md](docs/match.md).

The default backend uses fixed rules: no model, no network. `--backend claude` has Claude Opus write
the queries, score the candidates and write the external searches, through the Claude Agent SDK, with
no name, phone, email or address in any prompt.

**Checked once against the real model** (2 December 2026, `claude-opus-5-5`, the first 3 job orders
of the queue): 6 calls, no failure or fallback, 21,606 input and 5,579 output tokens, SDK-estimated
$0.26 ($0.09 per order), 19 s per order (p50) against 0.4 s for the rules. Both backends put the
same 17 truly strong rows in their top 10. Claude's lists were shorter (20 rows, rules 28) because
its search plans filtered harder: they retrieved 7, 6 and 8 people where the rules retrieved 50 each
time. Its higher share of strong rows (85% against 61%) comes from that, not from finding more strong
people. All three orders met their target in the first round, so rewriting a search and writing
external search strings have **not** run against the real model. Three orders cannot compare
quality. Replayable traces of both backends: `data/evaluation/claude_traces/`.

### Measured on the synthetic set

Rule backend, 42 orders, 600 resumes, `BAAI/bge-small-en-v1.5` embeddings; this is the run committed
in `data/match/rules/`. It took 12 s on six CPU cores after the database was built, with no model
calls and no cost.

| | |
|---|---|
| orders that met their target in round 1 | 41 of 42 |
| thin after 4 rounds | 1 (7 of 10 qualified) |
| rounds run | 45 |
| candidates scored / qualified | 589 / 573 |
| shortlist rows truly strong or partial fits | 401 of 406 (98.8%) |
| shortlist rows truly strong | 270 of 406 (66.5%) |
| qualified rows truly strong or partial fits | 401 of 401 (100%) |
| truly strong people on the shortlists, of those that could fit | 270 of 274 (98.5%) |
| truly strong people scored at all | 281 of 285 (98.6%) |
| truly strong or partial people scored at all | 573 of 817 (70.1%) |

**Read these numbers narrowly.**

- The same project wrote the data, the extraction rules, the checks and the labelling rule. The
  checks use the label's thresholds, so these figures mostly measure extraction and retrieval, not
  whether the shortlist is a good hiring judgement. Held-out job orders are measured in
  [Evaluation](#evaluation).
- The rule backend's score weights and shortlist order were adjusted once after a first comparison
  with the answer key (strong people on the shortlists went from 256 to 270).
- The retry loop is barely exercised: the generator builds enough strong fits for nearly every
  order, so 41 stop after one search.
- This is not better than the ranking saved at ingestion, which put 272 of 274 strong people in its
  top 10. The loop adds evidence, reasons, retries and the decision record.
- Only 70% of fitting people are ever scored. Of the 244 never scored, 237 are partial fits that
  lack a must-have skill: the evidence gate leaves them out by design.
- Evidence is a skill name found in the resume. The rules cannot tell "used Kubernetes" from "no
  Kubernetes experience".
- 573 of 589 scored candidates qualify, so under the rule backend the evidence gate and the filters
  do most of the selecting, and the score mainly orders.

## Labelling rule

Each of the 42 x 600 pairs is labelled by `recruit_ai/synth/fit_labelling.py` from the true profile and the
true requirements. Each criterion is `pass`, `near` or `fail`:

| Criterion | pass | near | fail |
| --- | --- | --- | --- |
| skills | has every must-have | lacks exactly one and has at least two | otherwise |
| experience | inside the band | within 1.5 years outside it | further out |
| location | remote order, or lives in the job city, or lists it as preferred | open to relocation | otherwise |
| notice | at most the limit | at most limit + 30 days | longer |
| budget | expected pay at most the budget | at most budget x 1.15 | higher |

The **notice limit** is the smallest of: 90 days; 15 days for an immediate joiner; N for "close
within N days"; the stated maximum notice.

- **strong**: every criterion passes.
- **partial**: no criterion fails and at most two are `near`.
- **poor**: everything else.

Good-to-have skills, urgency and number of positions do not affect the label. Role title does not
either: anyone who meets the criteria counts. Each record in `ground_truth.jsonl` includes the
per-criterion results.

Labels reflect the truth, not what a resume says. Where a resume omits or misstates a field, a
pipeline cannot recover it, so an evaluation may want to report messy candidates separately.

To give every order enough matches, the generator builds five candidates per order to be strong fits
and three to miss one criterion narrowly. The rest of the pool is drawn independently of the orders.
Match rates are therefore higher than chance and say nothing about a real labour market.

## Not built yet

Recruiter UI and OCR for image-only files.
