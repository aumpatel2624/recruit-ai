# Resume ingestion and search

## Steps

Each resume is processed on its own, in one database transaction, so profiles can be added one at a
time and a bad file changes nothing.

1. **Text.** PDF (text layer only; there is no OCR), DOCX including layout tables, and TXT.
2. **Profile.** One adapter, two backends: `rules` (default) and `claude`.
3. **Redaction.** Name, phone, email and address are removed before text is indexed, embedded or
   sent to a model.
4. **De-duplication.** The record joins an existing person or starts a new one.
5. **Embedding.** A summary chunk and chunks of the redacted resume, embedded locally.
6. **Ranking.** The profile is assessed against every order in `data/parsed/job_orders.jsonl`.
7. **Save.** SQLite database `data/index/candidates.db`.

A file whose content and backend are unchanged is skipped, and its saved matches are not
recomputed: rebuild after the job orders change. A changed file replaces its record. The record id
is the file name without its suffix, so two files may not share it.

## Profile fields

Each field is `{"value", "status", "origin", "raw"}`, the same shape as in
[parser.md](parser.md). `false` and `0` are values; a field that was not read is `not_found`.

`name`, `email`, `phone`, `headline`, `current_city`, `preferred_cities`, `open_to_relocate`,
`skills`, `experience_years`, `stated_experience_years`, `history_experience_years`,
`notice_period_days`, `current_ctc_lpa`, `expected_ctc_lpa`, `history`, `education`,
`certifications`.

- `skills` come from the skills section. Without one they come from the summary and job bullets,
  with job titles blanked out. Skill and city aliases are those of the job-order parser; an unknown
  skill in a skills section is kept as written.
- `experience_years` is the stated total, unless it differs from the dated history by more than one
  year; then the history wins and a warning is recorded. Overlapping jobs count once.
- Open-ended jobs are counted up to 30 November 2026, the reference date of the synthetic set.
  Use `--as-of` for other data.

## Claude backend

```sh
# Repository owner, local runs: the OAuth token made by `claude setup-token`
export CLAUDE_CODE_OAUTH_TOKEN=...
# Other users: use your own API key instead
# export ANTHROPIC_API_KEY=...
python -m recruit_ai.ingest --extractor claude --limit 20 --index data/index-claude
```

It calls Claude Sonnet (`claude-sonnet-5-5`; `--model` or `RECRUIT_AI_MODEL` changes it) through
the Claude Agent SDK (`claude-agent-sdk`), one structured-output request per resume, with no tools
and low effort.

**Which credential.** The repository owner runs this backend locally with `CLAUDE_CODE_OAUTH_TOKEN`
(from `claude setup-token`). Other users should use `ANTHROPIC_API_KEY`:
Anthropic directs developers building products to API keys; the
[Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview) says that, unless
previously approved, third-party developers may not offer claude.ai login or rate limits in their
products. The OAuth token route exists for the repository owner's own runs. This project offers no
Claude login.

**Credentials** are read only from the environment. The app does not store or log them, and removes
their values from error messages. The SDK runs with an empty temporary configuration directory, so
a login saved on the machine is not used, and the session transcript is deleted with the directory.
If both variables are set, the bundled CLI decides which one applies.

**What leaves the machine:** the resume sections other than the header and contact block, with
contact and address lines, email addresses, URLs, phone numbers, six-digit postal codes and every
part of the name removed. That still includes employers, dates, education, notice period and pay.
Location fields are read locally. If no name or no section heading is recognised, nothing is sent.
The bundled CLI adds its own text to each request: an environment note (temporary working
directory, platform, shell, OS version, date) and a random device id.

Redaction is rule-based and has only been tested on the synthetic layouts. An address or another
person's name written in free prose would pass through. Do not treat it as sufficient for real data.

**Cache and limits.** Answers are cached in `data/cache/claude/`, keyed by a hash of the model,
instructions, schema and redacted text. `--limit N` caps the files of a run. A failed call falls
back to the rule backend with a warning; after three failures in a row no more calls are made. Such
records are stored as `rules`, so a later run retries them. The command then exits with status 1
and prints calls, cache hits, tokens and seconds.

## De-duplication

Records are one person when any of these holds. Matching is transitive.

| Reason | Condition |
|---|---|
| `identical_text` | same letters and digits |
| `email`, `phone` | same address or last ten digits, and the names do not disagree |
| `name_and_history` | compatible names and at least half of the shorter history has the same employer and start month |
| `name_education_skills` | compatible names, same degree, institution and year, and skill overlap of at least 0.6 |

Names are compatible when family names agree (small typos allowed) and first names agree or one is
the initial of the other. A shared email or phone under a different name is not merged; it is
traced as `dedup.review`. A matching name alone never merges.

## Search

```sh
python -m recruit_ai.search "snowflake developer who knows dbt" --city Pune --max-notice 45
python -m recruit_ai.search --skill Kubernetes --skill Terraform --min-exp 5 --max-pay 30
python -m recruit_ai.search --order QUE-6279          # saved shortlist for a job order
```

Filters (`--skill`, `--min-exp`, `--max-exp`, `--city` with `--relocation`, `--max-notice`,
`--max-pay`) are applied first. A profile with no value for a filtered field is left out unless
`--include-unknown`. The query is then ranked by BM25 keywords (SQLite FTS5) and by cosine
similarity of the best chunk, and the two rankings are combined by reciprocal rank fusion.
`--mode keyword` or `--mode semantic` uses one. Results are one per person. `--json` prints rows for
another program, including the best-matching chunk.

## Ranking

Each pair is checked on skills, experience, location, notice and budget with the thresholds of the
README's labelling rule; a value the resume does not give is `unknown`. **strong**: all pass.
**partial**: no failure and at most two checks short of a pass. **poor**: the rest, which is not
saved. The score (0 to 1) weighs must-have coverage 0.5, good-to-have 0.1 and the other four
checks 0.1 each. Order within a verdict is score, then embedding similarity.

## Index

`data/index/` and `data/cache/` are not in git. `python -m recruit_ai.ingest --rebuild` recreates
the database and trace. The embedding model (`BAAI/bge-small-en-v1.5`, through `fastembed`) is
downloaded once, on first use, into `data/cache/models/`. `--embedder hashing` needs no download and
matches shared words only; tests use it. An index keeps the embedder it was built with.

The database holds contact details, so treat it as personal data. Searchable text, vectors and the
trace do not contain them.

## Trace

`data/index/trace.jsonl` has the event schema of [parser.md](parser.md). It is appended to, and
`seq` keeps counting, until `--rebuild`. `source_file` is the resume file name, `order_id` is set on
`rank.match` and on a `search.query` for one order, and `data.candidate_id` names the record.

| Step | `data` |
|---|---|
| `run.start` | `extractor`, `embedder`, `files`, `orders` |
| `source.open` | `channel` (`resume`) |
| `source.skip` | none |
| `source.unchanged` | none |
| `source.error` | `error`, `detail` |
| `text.extract` | `characters`, `format` |
| `llm.call` | `model`, `cached`, and `input_tokens`, `output_tokens`, `cost_usd`, `seconds` for a call |
| `extract.fallback` | `reason` |
| `extract.profile` | `extractor`, `profile` (without contact fields), `not_found` |
| `extract.warning` | none |
| `pii.redact` | `characters`, `removed` (inline replacements; dropped lines are not counted) |
| `pii.withheld` | none |
| `dedup.new` | none |
| `dedup.match` | `person_id`, `matches` (`candidate_id`, `reasons`), `merged_people` |
| `dedup.review` | `other`, `notes` |
| `index.embed` | `chunks`, `embedder` |
| `rank.match` | top three: `position`, `verdict`, `score`, `similarity`, `checks`, `missing_skills`, `urgent` |
| `rank.done` | `orders`, `strong`, `partial` |
| `index.save` | `person_id` |
| `run.end` | `people`, `added`, `unchanged`, `skipped`, `failed`, `duplicates`, `llm` (call totals or null) |
| `search.query` | `query`, `mode`, `filters`, `results` |

The `person_id` in an event is the one at that moment; a later record can merge two persons. The
database holds the current value.
