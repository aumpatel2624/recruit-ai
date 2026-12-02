# Job-order parser

`python -m recruit_ai.parser` reads `<input>/{email,excel,vms}` and writes three files to `<out>`.
The defaults are `data/synthetic/job_orders` and `data/parsed`. The same input gives the same
output; nothing depends on the clock. The command exits with status 1 when a file cannot be parsed
or no job order is found. The other files are still processed and written.

## `job_orders.jsonl`

One job order per line, one order per role.

| Key | Meaning |
|---|---|
| `order_id` | `<source file>#<client reference>`; `~2`, `~3` is added if a reference repeats |
| `source` | `file` (relative to the input directory), `format` and `locator` (role number, sheet and rows, array index or CSV line) |
| `vms` | true when the order came from a VMS export |
| `urgent` | queue flag: true for every VMS order and for any order the source marks urgent |
| `urgency_reasons` | `vms`, `stated_priority` |
| `fields` | the fields below |

Each field is `{"value", "status", "origin", "raw"}`. `status` is `parsed` or `not_found`; a field
that is not found has a null value. `origin` says where the value was read and `raw` holds the
source wording where one was converted.

Fields: `client`, `client_ref`, `title`, `positions`, `must_have`, `good_to_have`,
`min_experience_years`, `max_experience_years`, `city`, `work_mode`, `budget_max_lpa`,
`immediate_joiner`, `close_within_days`, `max_notice_days`, `effective_notice_limit_days`,
`stated_urgent`, `received_on`, `deadline`.

- `stated_urgent` is what the source says. It can be false on a VMS order whose `urgent` flag is true.
- `received_on` is the client's date in a forwarded email (the outer `Date` header if that is
  missing), `opened_on` in a VMS export, and the "as on" date of an Excel tracker, which is a
  snapshot date rather than the date the order opened. Requisition forms carry no date.
- `deadline` is `received_on` plus `close_within_days`, and `not_found` without both.
- `effective_notice_limit_days` is the smallest of 90, 15 for an immediate joiner,
  `close_within_days` and `max_notice_days`. It is `not_found` when no joining terms were read.

In emails the body wins over the attachment. The attachment supplies the skills, and fills in what
the body leaves out, such as the city of a remote role.

## `queue.json`

A list in priority order, sorted by:

1. VMS orders first.
2. Orders the source marks urgent.
3. Earliest `deadline`; orders without one go last.
4. Immediate joiner.
5. Oldest `received_on`; orders without one go last.
6. `order_id`.

## `trace.jsonl`

One event per line, in the order the steps ran. A UI can replay the file from top to bottom.

| Key | Type | Meaning |
|---|---|---|
| `v` | integer | schema version, currently 1 |
| `seq` | integer | 1, 2, 3, ... |
| `step` | string | one of the steps below |
| `level` | string | `info`, `warning` or `error` |
| `source_file` | string or null | file the step worked on |
| `order_id` | string or null | job order the step worked on |
| `message` | string | short human-readable text |
| `data` | object | details that depend on the step |

| Step | `data` |
|---|---|
| `run.start` | none |
| `source.open` | `channel` |
| `source.skip`, `source.empty` | none |
| `source.error` | `error`, `detail` |
| `email.unwrap` | `depth`, `subject` |
| `email.denoise` | `signature_lines`, `disclaimer_lines` |
| `email.attachment` | `attachment`, and `reference` or `error` |
| `email.split` | `references` |
| `email.match` | `attachment` when one is involved |
| `excel.sheet` | `sheet`, and `layout`, `orders` when it holds orders |
| `vms.load` | `layout`, `orders` |
| `order.parsed` | `order` (the full record), `not_found` (field names) |
| `order.duplicate` | none |
| `queue.place` | `position`, `vms`, `urgent`, `deadline` |
| `run.end` | `orders`, `failed_files` |

The forwarding note above the client's message, including internal instructions, is not copied into
records or the trace.
