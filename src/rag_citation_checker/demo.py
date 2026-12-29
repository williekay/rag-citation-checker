"""Offline demo on the synthetic fixture I wrote: sample answer, labelled
fixture metrics, plus the negation and number-normalisation rules, and a
stored check history entry.
"""
from .checker import check_answer, evaluate_fixture
from .fixtures import DOCUMENTS, LABELLED_CLAIMS, SAMPLE_ANSWER
from .service import CheckerService
from .storage import CheckerRepository


def run_demo():
    print("RAG citation checker demo (word-overlap support, no LLM judge)")
    print("Documents and claims are synthetic, written and labelled by me.")
    report = check_answer(SAMPLE_ANSWER, DOCUMENTS)
    for c in report.claims:
        print(f"  [{c.status:>11}] overlap={c.overlap:.2f} {c.claim}  ({c.detail})")
    print(f"Sample answer: {report.supported}/{report.total} claims supported "
          f"({report.support_rate:.1%}), {len(report.flagged)} flagged, "
          f"citation coverage {report.citation_coverage:.1%}")
    m = evaluate_fixture(LABELLED_CLAIMS, DOCUMENTS)
    print(f"\nLabelled fixture: {len(LABELLED_CLAIMS)} claims, "
          f"precision={m['precision']:.3f} recall={m['recall']:.3f} "
          f"accuracy={m['accuracy']:.3f} (tp={m['tp']} fp={m['fp']} "
          f"fn={m['fn']} tn={m['tn']})")

    examples = [
        "The warranty does not cover bug fixes [doc:warranty].",
        "The flagship package starts at $2,800 [doc:fees].",
        "The flagship package starts at 2.8k dollars [doc:fees].",
        "Every build includes a ninety day warranty [doc:warranty].",
        "Hosting includes daily backups [doc:hosting] and the care plan "
        "costs 250 dollars [doc:fees].",
    ]
    print("\nRule examples:")
    for example in examples:
        result = check_answer(example, DOCUMENTS).claims[0]
        print(f"  [{result.status:>11}] {example}  ({result.detail})")

    service = CheckerService(repository=CheckerRepository(":memory:"))
    service.seed_fixture()
    check_id, stored = service.check(SAMPLE_ANSWER)
    print(f"\nstored check #{check_id}: summary={stored.summary()}")
    print(f"service stats: {service.stats()}")


if __name__ == "__main__":
    run_demo()
