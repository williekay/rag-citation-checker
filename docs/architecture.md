# Architecture

| Layer | Module | Responsibility |
| --- | --- | --- |
| Domain | `checker.py` | Citation parsing, claim splitting, overlap, number and negation rules |
| Fixture | `fixtures.py` | Synthetic documents and labelled claims I wrote |
| Storage | `storage.py` | SQLite documents and check history |
| Service | `service.py` | Seed/add documents, check-and-store, fixture evaluation |
| Interface | `cli.py` | Subcommands; `check --strict` as a CI gate |
| Cross-cutting | `config.py`, `errors.py`, `logging_setup.py` | Env config, typed errors, JSON logs |

## The two hard rules, and why they are scoped the way they are

Overlap alone cannot catch a wrong number or an inverted claim, so both
are hard rules checked before the threshold:

- **Numbers.** Every number in a claim must appear in a cited document,
  after normalisation. "$2,800", "2.8k", and "ninety" all normalise, so
  formatting differences do not false-flag, but "999" against a doc that
  says 2800 still fails.
- **Negation.** A negation only counts when it sits within three words
  before a word the claim and document share. My first attempt compared
  whole-text negation and immediately false-flagged the hosting fixture,
  whose document says "included at no extra charge" while the claim is
  about backups. Scoping to shared words catches "does not cover bug
  fixes" in both directions and leaves unrelated negations alone. There
  are tests for all three cases.

## What overlap is and is not

Overlap is the fraction of a claim's content words (stopwords removed,
crude stemming) present in the union of its cited documents. It is
explainable: every unsupported verdict lists the missing words. It is not
entailment, and the README keeps saying so.
