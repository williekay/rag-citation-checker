# RAG Citation Checker

I built this because a RAG answer with citations can still be wrong: the
cited document may not exist, or it may not actually say what the claim
says. This checker parses `[doc:id]` citations, verifies each cited
document exists, and checks whether each claim sentence is supported by
the text it cites. Documents and check history persist in SQLite, and
`check --strict` works as a CI gate on generated answers.

Support is content-word overlap (with crude stemming, so hosting/hosted
match) against the union of the cited documents, plus two hard rules:

- **Numbers must match.** Any number in a claim must appear in a cited
  document, after normalising commas, currency, k/m suffixes, and
  spelled-out numbers. "Starts at 999 dollars" fails against a doc that
  says 2800; "$2,800", "2.8k", and "ninety day warranty" all pass against
  their digit forms.
- **Negation must match.** "The warranty does not cover bug fixes" is
  flagged against a doc that says it covers them, and the reverse
  inversion is flagged too. The check is scoped to negations near words
  the claim and document share, so a doc saying "at no extra charge"
  does not false-flag a claim about backups.

No LLM judge, no network calls. Python 3.11+, standard library only.

## Architecture

```mermaid
flowchart LR
    CLI[cli.py] --> Service[service.py]
    Service --> Checker[checker.py<br/>overlap + hard rules]
    Service --> Repo[(storage.py<br/>SQLite docs + history)]
    Fixtures[fixtures.py<br/>synthetic docs + labels] --> Service
    Config[config.py<br/>env settings] --> Service
```

Every verdict explains itself: status, overlap, a detail string naming
the rule that fired, and the claim words missing from the cited docs.
Summaries add support rate, citation coverage, and per-status counts.
Design notes, including why the negation rule is scoped the way it is,
are in [docs/architecture.md](docs/architecture.md); CLI reference in
[docs/api.md](docs/api.md).

## Quickstart

```bash
python scripts/demo.py
PYTHONPATH=src python -m rag_citation_checker --db checker.db seed
PYTHONPATH=src python -m rag_citation_checker --db checker.db check \
  --answer 'The care plan costs 250 dollars per month [doc:fees].' --strict
PYTHONPATH=src python -m rag_citation_checker --db checker.db evaluate
PYTHONPATH=src python -m rag_citation_checker --db checker.db history
make test
docker compose run --rm rag-citation-checker   # demo in a container
```

Configuration is environment-only (see `.env.example`): database path,
default threshold, log level.

## CLI usage, real output

```bash
$ rag-citation-checker --db checker.db check --strict --answer \
  'The care plan costs 250 dollars per month [doc:fees]. Revenue doubles in thirty days.'
[  supported] overlap=1.00 The care plan costs 250 dollars per month [doc:fees].  (overlap 1.00 >= 0.35)
[    uncited] overlap=0.00 Revenue doubles in thirty days.  (no citation on this claim)
1/2 supported (50.0%), 1 flagged
# exit code 1 because --strict and a claim was flagged
```

## Demo results, measured

`python scripts/demo.py` on the synthetic fixture (four documents, ten
labelled claims, and a sample answer, all written and labelled by me),
re-run 2026-12-29:

```
Sample answer: 3/5 claims supported (60.0%), 2 flagged, citation coverage 80.0%
  [missing_doc] We also offer a lifetime money back guarantee on every project [doc:guarantee].
  [    uncited] Our clients see revenue double within thirty days.
Labelled fixture: 10 claims, precision=1.000 recall=1.000 accuracy=1.000 (tp=5 fp=0 fn=0 tn=5)

Rule examples:
  [unsupported] The warranty does not cover bug fixes [doc:warranty].  (negation mismatch: claim negates but cited doc does not)
  [  supported] The flagship package starts at $2,800 [doc:fees].  (overlap 0.75 >= 0.35)
  [  supported] The flagship package starts at 2.8k dollars [doc:fees].  (overlap 1.00 >= 0.35)
  [  supported] Every build includes a ninety day warranty [doc:warranty].  (overlap 0.83 >= 0.35)
```

Read that precision honestly: the fixture is 10 claims I wrote and
labelled, so 1.000 means the checker agrees with me on my own examples,
nothing more. The useful signal is the flagging behaviour: a citation to
a document that does not exist, an uncited revenue claim, and a negated
claim all get caught, while formatting variants of correct numbers pass.

## Tests

29 tests, standard library `unittest`, all offline:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

They cover citation parsing, claim splitting, supported/unsupported/
missing/uncited verdicts, the wrong-number rule, threshold behaviour,
number normalisation (commas, currency, k/m, spelled-out, compounds),
negation inversion in both directions plus the unrelated-negation case,
multi-citation union overlap, missing-words explanations, summary and
coverage math, document CRUD and search, check history, config
validation, and CLI round-trips including the strict exit code. CI runs
them on Python 3.11 and 3.12, runs the demo, and greps for common
credential shapes.

## Design decisions and tradeoffs

- **Explainable overlap over a judge model.** Every flag can be traced to
  missing words, a number, or a negation. An LLM judge would catch more
  and explain less, and would need keys and spend to test honestly.
- **Hard rules before threshold.** A wrong number or inverted negation is
  wrong at any overlap; letting a high overlap outvote them was the
  original design's weakest point.
- **Scoped negation.** Whole-text negation comparison false-flagged real
  fixture claims within minutes. Scoping to shared words is a heuristic
  with tests on both sides, not a solution to negation in general.
- **History in SQLite.** Checking generated answers is a repeated act;
  support-rate history is how I would notice a prompt change degrading
  citations.

## Honest limitations

- Word overlap is not entailment. A claim can share vocabulary with a doc
  and still misrepresent it in ways the number and negation rules do not
  cover (wrong actor, wrong timeframe, cherry-picked clause).
- Spelled-out numbers cover units, tens, compounds, and hundred/thousand
  scales. "Twenty-eight hundred" and fractions are not handled.
- Claim splitting is sentence based; a citation covering two sentences
  only attaches to its own sentence, and abbreviations can split claims
  wrongly.
- Threshold 0.35 is a default I picked on this fixture, not a tuned
  value. On a real corpus it would need labelled data I do not have here.

## Roadmap

- Chunk-level citations (`[doc:id#section]`) so support is checked
  against the cited passage, not the whole document.
- A larger labelled fixture built from deliberately corrupted claims, so
  precision/recall mean something beyond my own examples.
- Optional embedding-similarity scorer behind the same interface, for
  comparison against overlap on the same fixture.

## License

MIT. See [LICENSE](LICENSE).

Docker build and run verified Dec 29, 2026: image `williekay/rag-citation-checker:local` built from this Dockerfile and the container default demo command exited 0.
