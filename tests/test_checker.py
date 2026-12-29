import unittest
from rag_citation_checker.checker import (check_answer, evaluate_fixture,
    overlap_ratio, parse_citations, split_claims)
from rag_citation_checker.fixtures import DOCUMENTS, LABELLED_CLAIMS, SAMPLE_ANSWER

class TestChecker(unittest.TestCase):
    def test_parse_citations(self):
        self.assertEqual(parse_citations("a [doc:fees] b [doc:x-1] c"), ["fees", "x-1"])
        self.assertEqual(parse_citations("no citations here"), [])
    def test_split_claims_keeps_citation_with_sentence(self):
        claims = split_claims("One claim [doc:fees]. Second claim [doc:hosting].")
        self.assertEqual(len(claims), 2)
        self.assertIn("[doc:fees]", claims[0])
    def test_supported_claim(self):
        r = check_answer("The care plan costs 250 dollars per month [doc:fees].", DOCUMENTS)
        self.assertEqual(r.claims[0].status, "supported")
    def test_unsupported_claim_flagged(self):
        r = check_answer("The care plan includes free unlimited redesigns and a new logo quarterly [doc:fees].", DOCUMENTS)
        self.assertEqual(r.claims[0].status, "unsupported")
    def test_missing_doc_flagged(self):
        r = check_answer("A guarantee exists [doc:nope].", DOCUMENTS)
        self.assertEqual(r.claims[0].status, "missing_doc")
    def test_uncited_claim_flagged(self):
        r = check_answer("Revenue doubles in thirty days.", DOCUMENTS)
        self.assertEqual(r.claims[0].status, "uncited")
    def test_overlap_ratio_bounds(self):
        self.assertEqual(overlap_ratio("daily backups", DOCUMENTS["hosting"]), 1.0)
        self.assertEqual(overlap_ratio("quantum bananas", DOCUMENTS["hosting"]), 0.0)
    def test_sample_answer_counts(self):
        r = check_answer(SAMPLE_ANSWER, DOCUMENTS)
        self.assertEqual(r.total, 5)
        self.assertEqual(r.supported, 3)
        self.assertEqual(len(r.flagged), 2)
    def test_fixture_precision_recall(self):
        m = evaluate_fixture(LABELLED_CLAIMS, DOCUMENTS)
        self.assertEqual(m["tp"] + m["fp"] + m["fn"] + m["tn"], len(LABELLED_CLAIMS))
        self.assertGreaterEqual(m["precision"], 0.8)
        self.assertGreaterEqual(m["recall"], 0.8)
    def test_wrong_number_flagged_even_with_high_overlap(self):
        r = check_answer("The flagship package starts at 999 dollars [doc:fees].", DOCUMENTS)
        self.assertEqual(r.claims[0].status, "unsupported")
        self.assertIn("999", r.claims[0].detail)
    def test_threshold_is_configurable(self):
        claim = "The care plan includes hosting and priority phone support [doc:fees]."
        self.assertEqual(check_answer(claim, DOCUMENTS, 0.1).claims[0].status, "supported")
        self.assertEqual(check_answer(claim, DOCUMENTS, 0.99).claims[0].status, "unsupported")

if __name__ == "__main__":
    unittest.main()
