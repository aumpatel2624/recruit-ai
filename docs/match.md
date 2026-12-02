# Matching loop

```sh
python -m recruit_ai.ingest --rebuild                  # the candidate database, once
python -m recruit_ai.match run                         # rule backend, the whole queue
python -m recruit_ai.match run --order BRI-6194        # one order
python -m recruit_ai.match show --order BRI-7594       # shortlist, gaps, decisions
python -m recruit_ai.match decide --order BRI-7594 --candidate CAND-0115 --accept --by "your name"
python -m recruit_ai.match decide --order BRI-7594 --candidate CAND-0281 --reject --by "your name" --note "reason"
python -m recruit_ai.match forward --order BRI-7594    # releases accepted candidates only
python -m recruit_ai.evaluation.match_accuracy         # compares a run with the answer key
```

The loop reads `data/parsed/` and the candidate database, never the answer key. Orders are taken in
queue order, VMS orders first. `run` replaces the earlier run in its output directory
(`data/match/<backend>/`, or `--out`).

## One round

1. **Plan.** One to three free-text queries and a set of search filters.
2. **Retrieve.** Hybrid search for each query, combined by reciprocal rank fusion: up to 50 people.
3. **Evidence gate.** A person not seen in an earlier round is scored only if every must-have skill
   has evidence: it is among the extracted skills, or the summary or experience text of the redacted
   resume names it. Job titles and employer names do not count. The others are traced with what they
   lack.
4. **Score.** Score 0 to 100, reasons, gaps. Experience, location, notice and budget are checked by
   fixed rules (`pass`, `near`, `fail`, `unknown`, thresholds of the README's labelling rule).
5. **Judge.** The quality rule below decides whether to stop or to rewrite the search.

## Quality rule

A candidate **qualifies** when all of these hold:

- evidence for every must-have, none of it rejected by the scorer;
- score at least 70;
- no check is `fail`, and at most two checks are `near` or `unknown`.

The **target** is two qualified people per position, at least 5 and at most 10. Results are **good**
when the qualified people found over all rounds reach the target. Otherwise the search is rewritten
and run again. The loop also stops after 4 rounds, or when the backend has no search it has not
already tried. The reason for each retry is the previous round's counts: retrieved, new, lacking
evidence, scored, qualified and failed checks.

An order that ends below its target is **thin**, and gets search strings for the recruiter to run by
hand: Naukri keywords and filters, and a LinkedIn boolean with a location filter. Nothing here
contacts or scrapes those sites. An order with no parsed must-have skill is not matched
(`blocked_no_must_have`).

The shortlist holds up to 10 people: qualified first, then those without rejected evidence, then
fewer failed checks, then higher score. Entries that do not qualify are shown as **stretch**.

## Backends

| | `rules` (default) | `claude` |
|---|---|---|
| queries | a fixed ladder of four searches | written by the model from the role and earlier rounds |
| score | evidence strength 0.56, good-to-have 0.04, four checks 0.1 each | model, 10 candidates per request |
| evidence | cannot reject what the gate found | may reject a must-have, which disqualifies |
| external searches | built from skill aliases | written by the model; unusable strings are replaced by the rule ones |

The rule ladder: (1) role and skills, filtered to the `near` bounds of each check; (2) the same,
only people who list every must-have; (3) other wordings of the skills, keeping resumes that leave a
filtered field out; (4) location, notice and pay filters dropped, to find stretch candidates.

A model cannot raise anyone above a failed check: the checks and the qualification rule stay fixed.

## Claude backend

```sh
# Repository owner, local runs: the OAuth token made by `claude setup-token`
export CLAUDE_CODE_OAUTH_TOKEN=...
# Other users: use your own API key instead
# export ANTHROPIC_API_KEY=...
python -m recruit_ai.match run --backend claude --order BRI-7594
```

Claude Opus (`claude-opus-5-5`; `--model` or `RECRUIT_AI_MATCH_MODEL` changes it) through the Claude
Agent SDK, structured output, no tools, medium effort. Without `--order` or `--limit` it matches
only the first 3 orders of the queue. Credentials are handled as for ingestion
([ingest.md](ingest.md)): read from the environment only, never stored or logged, no login offered,
and a login saved on the machine is not used. The repository owner runs this backend locally with
`CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`); other users should use
`ANTHROPIC_API_KEY`, as Anthropic directs developers building products to API keys.

**What is sent:** the role (title, positions, skills, experience band, city, work mode, budget,
notice limit) without the client's name or reference. Per candidate, under a temporary label such as
`C01`: headline, skills, experience, notice period, expected pay, the check results, evidence quotes
and up to 1,200 characters of summary and experience text. No name, phone, email, address, current
city or candidate id; email addresses, URLs, phone numbers and the name are replaced again before
sending. If a resume's name was not recognised, none of its free text is sent. Employers and dates
are sent. The redaction is rule-based and tested on synthetic layouts only: do not treat it as
sufficient for real data.

**Cache.** Answers are stored in `data/cache/match/`, keyed by a hash of the model, effort, prompt
version, instructions, schema and prompt. An answer is stored only after it passes validation.

**Failures.** A failed or unusable answer falls back to the rules for that step, with a
`match.fallback` warning; after three failures in a row no more requests are made. The command then
exits with status 1. Cost is the SDK's own estimate.

## Recruiter decision

Every shortlist ends as `awaiting_recruiter`. `decide` appends who decided what, in order,
(a rejection needs a reason) to `decisions.jsonl`; the latest decision on a candidate wins.
`forward` releases only candidates with a current accept, appends them to `forwarded.jsonl`, and
refuses when there is none. A decision is tied to a digest of the role and the shortlist entry: if a
later run changes either, the decision shows as `stale` and no longer releases anyone. Both files are
kept out of git. This is a record, not an access control: `--by` is not authenticated, and anyone who
can edit the files can edit the record.

`show`, `decide` and `forward` read `data/match/rules/`; give `--out` for another run.

## Run files

| File | Content |
|---|---|
| `run.json` | backend, model, embedder, quality rule, totals, tokens, cost, seconds |
| `results.jsonl` | one job order per line, in processing order: brief, target, rounds, shortlist, external searches |
| `trace.jsonl` | every step, in order |

`data/match/rules/` is committed, so a UI can replay it. It holds candidate ids, not names or contact
details; a viewer joins names from the candidate database. Timings differ between runs.

A shortlist entry has `rank`, `candidate_id`, `person_id`, `other_records`, `headline`,
`experience_years`, `current_city`, `notice_period_days`, `expected_ctc_lpa`, `score`, `qualifies`,
`checks`, `evidence` (skill to `how`: `used`, `stated` or `listed`, and `quote`), `reasons`, `gaps`,
`unsupported`, `scored_by` and `found_in_round`.

## Trace

The event schema of [parser.md](parser.md); `order_id` is set on every event of an order.

| Step | `data` |
|---|---|
| `run.start` | `orders`, `backend`, `model`, `embedder`, `records`, `rule`, `shortlist` |
| `order.start` | `position`, `vms`, `urgent`, `brief`, `target` |
| `plan.write` | `round`, `queries`, `filters`, `rationale`, `written_by` |
| `retrieve.query` | `round`, `query`, `filters`, `mode`, `results` |
| `retrieve.done` | `round`, `retrieved`, `new`, `candidates`, `seconds` |
| `evidence.gate` | `round`, `checked`, `passed`, `excluded` (`candidate_id`, `missing`) |
| `llm.call` | `task`, `model`, `cached`, `input_tokens`, `output_tokens`, `cost_usd`, `seconds`; nulls when the request failed |
| `match.fallback` | `task`, `reason` |
| `score.candidate` | `round`, `candidate_id`, `score`, `qualifies`, `checks`, `evidence`, `reasons`, `gaps`, `unsupported`, `scored_by` |
| `score.done` | `round`, `scored`, `seconds` |
| `quality.judge` | `good`, `round`, `retrieved`, `new`, `without_evidence`, `scored`, `newly_qualified`, `qualified`, `target`, `failed_checks` |
| `loop.retry` | `round`, `reason` |
| `loop.stop` | `rounds`, `reason` |
| `external.queries` | `naukri`, `linkedin`, `written_by` |
| `shortlist.final` | `status`, `qualified`, `thin`, `candidates` |
| `order.end` | `rounds`, `scored`, `qualified`, `seconds` |
| `run.end` | the content of `run.json` |

`decisions.jsonl` (`decision.record`: `candidate_id`, `decision`, `by`, `note`, `score`,
`qualifies`, `entry`) and `forwarded.jsonl` (`forward.release`: `candidates`) use the same schema.
