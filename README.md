# RAG Citation Checker

I built this because a RAG answer with citations can still be wrong: the cited
document may not exist, or it may not actually say what the claim says. This
checker parses `[doc:id]` citations, verifies each cited document exists, and
checks whether each claim sentence is supported by the text it cites.

Support is content-word overlap (with crude stemming, so hosting/hosted match)
plus a hard rule: any number in a claim must appear in the cited document, so
"starts at 999 dollars" fails against a doc that says 2800 even though every
other word matches. No LLM judge, no network calls.

## Architecture

- `src/rag_citation_checker/checker.py`: citation parsing, claim splitting,
  overlap scoring, `check_answer` (status per claim: supported, unsupported,
  missing_doc, uncited), and `evaluate_fixture` for precision/recall against
  labelled claims.
- `src/rag_citation_checker/fixtures.py`: four source docs, ten labelled
  claims, and a sample answer. I wrote and labelled these myself.
- `scripts/demo.py`: checks the sample answer, then scores the fixture.

## Quickstart

```bash
python scripts/demo.py
PYTHONPATH=src python -m unittest discover -s tests -v
```

Python 3.11+, standard library only. No dependencies, no API keys, works offline.

## Demo results (measured)

`python scripts/demo.py`:

```
Sample answer: 3/5 claims supported (60.0%), 2 flagged
  [missing_doc] ... lifetime money back guarantee ... [doc:guarantee]
  [    uncited] Our clients see revenue double within thirty days.
Labelled fixture: 10 claims, precision=1.000 recall=1.000 accuracy=1.000 (tp=5 fp=0 fn=0 tn=5)
```

Read that precision honestly: the fixture is 10 claims I wrote and labelled,
so 1.000 means the checker agrees with me on my own examples, nothing more.
The useful signal is the flagging behaviour on the sample answer: a citation
to a document that does not exist and an uncited revenue claim both get caught.

11 unit tests, all passing.

## Limitations

- Word overlap is not entailment. A claim can share vocabulary with a doc and
  still invert its meaning ("the warranty does not cover bug fixes" would
  score high). Negation handling is not implemented.
- The number check is exact string match on digits; "2,800" vs "2800" and
  spelled-out numbers are not normalised.
- Claim splitting is sentence based; a citation covering two sentences only
  attaches to its own sentence.
- Threshold 0.35 is a default I picked on this fixture, not a tuned value.

## License

MIT. See [LICENSE](LICENSE).
