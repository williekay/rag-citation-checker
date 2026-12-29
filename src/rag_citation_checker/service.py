"""Service layer: document store + checker + history + fixture evaluation."""
from __future__ import annotations

import re

from .checker import check_answer, evaluate_fixture
from .config import Settings
from .errors import ValidationError
from .fixtures import DOCUMENTS, LABELLED_CLAIMS
from .logging_setup import get_logger, log_event
from .storage import CheckerRepository

DOC_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


class CheckerService:
    def __init__(self, settings=None, repository=None):
        self.settings = settings or Settings()
        self.repository = repository or CheckerRepository(self.settings.database_path)
        self.logger = get_logger(level=self.settings.log_level)

    def add_document(self, doc_id, text):
        if not isinstance(doc_id, str) or not DOC_ID_RE.match(doc_id):
            raise ValidationError(
                "doc_id must be 1-128 chars of letters, digits, '_' or '-'")
        if not isinstance(text, str) or not text.strip():
            raise ValidationError("document text must be non-empty")
        created = self.repository.upsert_document(doc_id, text.strip())
        log_event(self.logger, "info", "document stored", doc_id=doc_id,
                  created=created)
        return {"doc_id": doc_id, "created": created, "chars": len(text.strip())}

    def seed_fixture(self):
        """Synthetic demo documents I wrote for the fixture, labelled as such."""
        created = []
        for doc_id, text in DOCUMENTS.items():
            if self.add_document(doc_id, text)["created"]:
                created.append(doc_id)
        return created

    def check(self, answer, threshold=None, store=True):
        threshold = self.settings.threshold if threshold is None else threshold
        documents = self.repository.all_documents()
        if not documents:
            raise ValidationError(
                "no documents stored; run seed or add-doc first")
        report = check_answer(answer, documents, threshold)
        check_id = self.repository.save_check(answer, report, threshold) \
            if store else None
        log_event(self.logger, "info", "answer checked", check_id=check_id,
                  total=report.total, supported=report.supported)
        return check_id, report

    def evaluate(self, threshold=None):
        threshold = self.settings.threshold if threshold is None else threshold
        documents = self.repository.all_documents() or DOCUMENTS
        result = evaluate_fixture(LABELLED_CLAIMS, documents, threshold)
        result["claims"] = len(LABELLED_CLAIMS)
        result["threshold"] = threshold
        result["note"] = ("fixture written and labelled by me; precision/recall "
                          "measure agreement with my labels, nothing more")
        return result

    def stats(self):
        return self.repository.counts()

    def health(self):
        return {"status": "ok", **self.repository.counts()}
