"""Offline demo on the built-in fixture."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from rag_citation_checker.checker import check_answer, evaluate_fixture
from rag_citation_checker.fixtures import DOCUMENTS, LABELLED_CLAIMS, SAMPLE_ANSWER

def main():
    print("RAG citation checker demo (word-overlap support, no LLM judge)")
    report = check_answer(SAMPLE_ANSWER, DOCUMENTS)
    for c in report.claims:
        print(f"  [{c.status:>11}] overlap={c.overlap:.2f} {c.claim}  ({c.detail})")
    print(f"Sample answer: {report.supported}/{report.total} claims supported "
          f"({report.support_rate:.1%}), {len(report.flagged)} flagged")
    m = evaluate_fixture(LABELLED_CLAIMS, DOCUMENTS)
    print(f"\nLabelled fixture: {len(LABELLED_CLAIMS)} claims, "
          f"precision={m['precision']:.3f} recall={m['recall']:.3f} "
          f"accuracy={m['accuracy']:.3f} (tp={m['tp']} fp={m['fp']} fn={m['fn']} tn={m['tn']})")

if __name__ == "__main__":
    main()
