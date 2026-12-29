import os
import tempfile
import unittest

from rag_citation_checker import (
    CheckerService, Settings, check_answer, claim_numbers,
)
from rag_citation_checker.cli import main as cli_main
from rag_citation_checker.errors import ConfigError, ValidationError
from rag_citation_checker.fixtures import DOCUMENTS, SAMPLE_ANSWER
from rag_citation_checker.storage import CheckerRepository


class NumberNormalisationTests(unittest.TestCase):
    def test_commas_currency_and_k_suffix(self):
        self.assertEqual(claim_numbers("starts at $2,800"), {"2800"})
        self.assertEqual(claim_numbers("starts at 2.8k dollars"), {"2800"})
        self.assertEqual(claim_numbers("budget 1.5m"), {"1500000"})

    def test_spelled_out_numbers(self):
        self.assertEqual(claim_numbers("ninety day warranty"), {"90"})
        self.assertEqual(claim_numbers("twenty-five dollars"), {"25"})
        self.assertEqual(claim_numbers("two hundred dollars"), {"200"})

    def test_normalised_numbers_match_documents(self):
        for claim in ("The flagship package starts at $2,800 [doc:fees].",
                      "The flagship package starts at 2.8k dollars [doc:fees].",
                      "Every build includes a ninety day warranty [doc:warranty]."):
            result = check_answer(claim, DOCUMENTS).claims[0]
            self.assertEqual(result.status, "supported", claim)


class NegationTests(unittest.TestCase):
    def test_claim_negation_inversion_flagged(self):
        result = check_answer(
            "The warranty does not cover bug fixes [doc:warranty].",
            DOCUMENTS).claims[0]
        self.assertEqual(result.status, "unsupported")
        self.assertIn("negation", result.detail)

    def test_document_negation_inversion_flagged(self):
        docs = {"policy": "The warranty does not cover theft or accidental damage."}
        result = check_answer(
            "The warranty covers theft [doc:policy].", docs).claims[0]
        self.assertEqual(result.status, "unsupported")
        self.assertIn("negation", result.detail)

    def test_unrelated_document_negation_not_flagged(self):
        # hosting doc says "at no extra charge"; a backups claim is fine.
        result = check_answer(
            "Hosting includes daily backups and SSL certificates [doc:hosting].",
            DOCUMENTS).claims[0]
        self.assertEqual(result.status, "supported")

    def test_matching_negation_supported(self):
        docs = {"policy": "The warranty does not cover theft."}
        result = check_answer(
            "The warranty does not cover theft [doc:policy].", docs).claims[0]
        self.assertEqual(result.status, "supported")


class ReportTests(unittest.TestCase):
    def test_summary_and_coverage(self):
        report = check_answer(SAMPLE_ANSWER, DOCUMENTS)
        summary = report.summary()
        self.assertEqual(summary["by_status"],
                         {"supported": 3, "missing_doc": 1, "uncited": 1})
        self.assertAlmostEqual(summary["citation_coverage"], 0.8)
        self.assertIn("fees", summary["cited_docs"])

    def test_multi_citation_union_overlap(self):
        claim = ("Hosting includes daily backups [doc:hosting] and the care "
                 "plan costs 250 dollars [doc:fees].")
        result = check_answer(claim, DOCUMENTS).claims[0]
        self.assertEqual(result.status, "supported")
        self.assertEqual(result.cited_ids, ["hosting", "fees"])

    def test_missing_words_explain_unsupported(self):
        result = check_answer(
            "The care plan includes free unlimited redesigns and a new logo every quarter [doc:fees].",
            DOCUMENTS).claims[0]
        self.assertEqual(result.status, "unsupported")
        self.assertTrue(result.missing_words)

    def test_validation_errors(self):
        with self.assertRaises(ValidationError):
            check_answer("   ", DOCUMENTS)
        with self.assertRaises(ValidationError):
            check_answer("A claim [doc:fees].", DOCUMENTS, threshold=2)


class ServiceAndStorageTests(unittest.TestCase):
    def setUp(self):
        self.service = CheckerService(repository=CheckerRepository(":memory:"))

    def test_seed_check_history_stats(self):
        self.assertEqual(len(self.service.seed_fixture()), 4)
        self.assertEqual(self.service.seed_fixture(), [])
        check_id, report = self.service.check(SAMPLE_ANSWER)
        self.assertEqual(report.supported, 3)
        history = self.service.repository.list_checks()
        self.assertEqual(history["total"], 1)
        stored = self.service.repository.get_check(check_id)
        self.assertEqual(stored["summary"]["supported"], 3)
        self.assertEqual(self.service.stats()["documents"], 4)
        self.assertEqual(self.service.health()["status"], "ok")

    def test_document_crud_and_search(self):
        self.service.add_document("extra", "Synthetic extra document text.")
        page = self.service.repository.list_documents(search="extra")
        self.assertEqual(page["total"], 1)
        self.assertIn("Synthetic", self.service.repository.get_document("extra")["text"])
        self.assertTrue(self.service.repository.delete_document("extra"))
        self.assertFalse(self.service.repository.delete_document("extra"))

    def test_document_validation(self):
        with self.assertRaises(ValidationError):
            self.service.add_document("bad id!", "text")
        with self.assertRaises(ValidationError):
            self.service.add_document("ok", "   ")

    def test_check_without_documents_raises(self):
        with self.assertRaises(ValidationError):
            self.service.check("A claim [doc:fees].")

    def test_evaluate_reports_honest_note(self):
        self.service.seed_fixture()
        result = self.service.evaluate()
        self.assertEqual(result["precision"], 1.0)
        self.assertIn("labelled by me", result["note"])

    def test_config_validation(self):
        self.assertEqual(Settings.from_env({"RCC_THRESHOLD": "0.5"}).threshold, 0.5)
        with self.assertRaises(ConfigError):
            Settings(threshold=2)
        with self.assertRaises(ConfigError):
            Settings.from_env({"RCC_THRESHOLD": "high"})


class CliTests(unittest.TestCase):
    def test_cli_round_trip_and_strict_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "checker.db")
            self.assertEqual(cli_main(["--db", db, "seed"]), 0)
            self.assertEqual(cli_main(["--db", db, "list-docs"]), 0)
            self.assertEqual(cli_main([
                "--db", db, "add-doc", "extra",
                "Synthetic extra document about backups."]), 0)
            self.assertEqual(cli_main(["--db", db, "show-doc", "extra"]), 0)
            good = "The care plan costs 250 dollars per month [doc:fees]."
            self.assertEqual(cli_main(
                ["--db", db, "check", "--answer", good, "--strict"]), 0)
            bad = "Revenue doubles in thirty days."
            self.assertEqual(cli_main(
                ["--db", db, "check", "--answer", bad, "--strict"]), 1)
            self.assertEqual(cli_main(["--db", db, "--json", "history"]), 0)
            self.assertEqual(cli_main(["--db", db, "show-check", "1"]), 0)
            self.assertEqual(cli_main(["--db", db, "evaluate"]), 0)
            self.assertEqual(cli_main(["--db", db, "stats"]), 0)
            self.assertEqual(cli_main(["--db", db, "health"]), 0)
            self.assertEqual(cli_main(["--db", db, "delete-doc", "extra"]), 0)


if __name__ == "__main__":
    unittest.main()


class ExtraCoverageTests(unittest.TestCase):
    def test_duplicate_citations_deduped(self):
        result = check_answer(
            "The care plan costs 250 dollars [doc:fees] [doc:fees].",
            DOCUMENTS).claims[0]
        self.assertEqual(result.cited_ids, ["fees"])
        self.assertEqual(result.status, "supported")

    def test_history_min_support_rate_filter(self):
        service = CheckerService(repository=CheckerRepository(":memory:"))
        service.seed_fixture()
        service.check(SAMPLE_ANSWER)
        service.check("The care plan costs 250 dollars per month [doc:fees].")
        page = service.repository.list_checks(min_support_rate=0.9)
        self.assertEqual(page["total"], 1)

    def test_threshold_from_settings(self):
        service = CheckerService(
            settings=Settings(threshold=0.99),
            repository=CheckerRepository(":memory:"))
        service.seed_fixture()
        _id, report = service.check(
            "The care plan includes hosting and priority phone support [doc:fees].")
        self.assertEqual(report.claims[0].status, "unsupported")
