# CLI notes

Global flags: `--db PATH`, `--json`. Citations in answers use `[doc:id]`.

| Command | Effect |
| --- | --- |
| `demo` | Sample answer, fixture metrics, rule examples |
| `seed` | Store the four synthetic fixture documents |
| `add-doc ID TEXT` / `add-doc ID --file F` | Create or update a document |
| `list-docs [--limit --offset --search]` | Paginated documents |
| `show-doc ID` / `delete-doc ID` | Inspect or remove a document |
| `check --answer TEXT` / `check --file F` `[--threshold T] [--strict] [--no-store]` | Check an answer; `--strict` exits 1 if any claim is flagged |
| `evaluate [--threshold T]` | Precision/recall on the labelled fixture |
| `history [--limit --offset --min-support-rate]` | Paginated past checks |
| `show-check ID` | One stored check with per-claim detail |
| `stats` / `health` | Document/check counts, average support rate |

Claim statuses: `supported`, `unsupported` (low overlap, wrong number, or
negation mismatch, with the reason in `detail`), `missing_doc`, `uncited`.
Summaries carry support rate, citation coverage, per-status counts, and
the cited document ids.
