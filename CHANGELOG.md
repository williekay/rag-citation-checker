# Changelog

## 0.2.0 - 2026-12-29

- Layered architecture: checker domain core, SQLite document/history
  repository, service layer, CLI with subcommands and a --strict CI gate.
- Negation-mismatch detection scoped to shared words, so inverted claims
  ("does not cover bug fixes") are flagged without false-flagging unrelated
  negations in a document ("at no extra charge").
- Number normalisation: commas, currency, k/m suffixes, and spelled-out
  numbers now compare equal to their digit forms in cited documents.
- Multi-citation union overlap, missing-words explanations, citation
  coverage and status summaries, paginated document/history listing.
- Env config, structured JSON logging, typed errors, Dockerfile + compose,
  expanded tests.

## 0.1.0

- Initial version: core implementation, demo, and unit tests.
