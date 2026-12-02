# Held-out set

Hand-written job orders and search queries that measure the pipeline on wording it was not built
against. All data is synthetic; clients and people are invented.

| File | Content |
|---|---|
| `job_orders/email/HE-*.eml` | `reworded`: numbered roles with a reference, other labels and wording |
| `job_orders/email/HP-*.eml` | `prose`: requirements in running text |
| `job_orders/vms/`, `job_orders/excel/` | `other_layout`: other keys, columns and headings |
| `job_profiles.jsonl` | what each order asks for, written by hand; evaluation only |
| `search_queries.jsonl` | `paraphrase` and `vague` queries; a candidate is relevant when the true skills include all of `relevant_skills` |

**How blind this set is.** It was written by an AI coding agent that had read the job-order email
reader, the shared value rules, the skill aliases and the generator's vocabulary. It had not read
the Excel or VMS readers, the generator's document templates or any resume text. It is held out from
tuning, not blind to the code.

**Rule.** Parser rules, skill aliases, ranking and search are not changed to fit these files. They
were committed before the evaluation code first ran on them. A pipeline change made after reading
the results turns this into a development set; write a new held-out set then.

A truth value of `null` means the order does not state it. Where an order gives no urgency,
`urgent` is `null`.
