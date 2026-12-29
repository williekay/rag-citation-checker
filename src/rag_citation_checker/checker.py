"""Parse [doc:id] citations, verify the docs exist, and check that each claim
sentence is actually supported by the text it cites (domain core).

Support is content-word overlap (crude stemming) against the union of the
cited documents, plus two hard rules:
- any number in a claim must appear in a cited document, after normalising
  commas, currency, k-suffixes, and spelled-out numbers ("2,800", "$2.8k",
  and "twenty-eight hundred" style values compare equal where they should);
- a negation mismatch is unsupported: if the claim negates ("does not
  cover") and no cited document negates, or the reverse, overlap alone
  would call an inverted claim supported, so it is flagged explicitly.

It is a cheap, explainable signal, not semantic proof, and the README
says so. No LLM judge, no network calls.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .errors import ValidationError

CITATION_RE = re.compile(r"\[doc:([A-Za-z0-9_-]+)\]")
STOPWORDS = set("the a an and or of to in is are was were be been it its this that "
                "with for on as at by from has have had but".split())
NEGATIONS = {"not", "no", "never", "without", "cannot", "can't", "doesn't",
             "don't", "isn't", "aren't", "won't", "nope"}
NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
}


def parse_citations(text):
    """Return cited doc ids in order of appearance, duplicates kept."""
    return CITATION_RE.findall(text)


def _stem(word):
    """Crude suffix stripping so hosting/hosted and covers/covering match."""
    for suffix in ("ing", "ed", "es", "s"):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            word = word[: -len(suffix)]
            break
    return word[:-1] if len(word) > 3 and word.endswith("e") else word


def content_words(text):
    words = re.findall(r"[a-z0-9]+", CITATION_RE.sub("", text).lower())
    return [_stem(w) for w in words
            if w not in STOPWORDS and w not in NEGATIONS and len(w) > 2]


def _normalise_number(value):
    number = float(value)
    return str(int(number)) if number == int(number) else str(number)


def claim_numbers(text):
    """Normalised numbers in text: digits (commas/currency/k-suffix handled)
    and spelled-out numbers including compounds like 'twenty-five' and
    scales like 'ninety days' or 'two hundred'."""
    cleaned = CITATION_RE.sub("", text).lower()
    numbers = set()
    for match in re.finditer(r"\$?\s*(\d[\d,]*(?:\.\d+)?)\s*(k|m)?\b", cleaned):
        value = float(match.group(1).replace(",", ""))
        if match.group(2) == "k":
            value *= 1_000
        elif match.group(2) == "m":
            value *= 1_000_000
        numbers.add(_normalise_number(value))
    words = re.findall(r"[a-z]+(?:-[a-z]+)?", cleaned)
    i = 0
    while i < len(words):
        parts = words[i].split("-")
        if all(p in NUMBER_WORDS for p in parts):
            value = sum(NUMBER_WORDS[p] for p in parts)
            # Optional scale word: "two hundred", "three thousand".
            if i + 1 < len(words) and words[i + 1] in ("hundred", "thousand"):
                value *= 100 if words[i + 1] == "hundred" else 1000
                i += 1
            numbers.add(_normalise_number(value))
        i += 1
    return numbers


def has_negation(text):
    words = set(re.findall(r"[a-z']+", CITATION_RE.sub("", text).lower()))
    return bool(words & NEGATIONS)


def _negates_shared_word(text, shared_stems):
    """True when a negation sits within three words before a word the claim
    and document share. This avoids flagging unrelated negations in a doc
    ("included at no extra charge") while catching inversions
    ("does not cover bug fixes")."""
    words = re.findall(r"[a-z']+", CITATION_RE.sub("", text).lower())
    for i, word in enumerate(words):
        if word in NEGATIONS:
            following = {_stem(w) for w in words[i + 1:i + 4]}
            if following & shared_stems:
                return True
    return False


def split_claims(answer):
    """Split an answer into claim sentences. A trailing citation stays with
    the sentence before it."""
    parts = re.split(r"(?<=[.!?])\s+", answer.strip())
    return [p.strip() for p in parts if p.strip()]


@dataclass
class ClaimResult:
    claim: str
    cited_ids: list
    status: str          # supported | unsupported | missing_doc | uncited
    overlap: float       # content-word overlap vs the union of cited docs
    detail: str
    missing_words: list = field(default_factory=list)

    def to_dict(self):
        return {"claim": self.claim, "cited_ids": self.cited_ids,
                "status": self.status, "overlap": self.overlap,
                "detail": self.detail, "missing_words": self.missing_words}


@dataclass
class CheckReport:
    claims: list = field(default_factory=list)

    @property
    def total(self):
        return len(self.claims)

    @property
    def supported(self):
        return sum(1 for c in self.claims if c.status == "supported")

    @property
    def flagged(self):
        return [c for c in self.claims if c.status != "supported"]

    @property
    def support_rate(self):
        return self.supported / self.total if self.total else 0.0

    @property
    def citation_coverage(self):
        """Fraction of claims carrying at least one citation."""
        if not self.total:
            return 0.0
        return sum(1 for c in self.claims if c.cited_ids) / self.total

    def summary(self):
        by_status = {}
        for claim in self.claims:
            by_status[claim.status] = by_status.get(claim.status, 0) + 1
        cited = sorted({doc for c in self.claims for doc in c.cited_ids})
        return {"total": self.total, "supported": self.supported,
                "flagged": len(self.flagged),
                "support_rate": round(self.support_rate, 4),
                "citation_coverage": round(self.citation_coverage, 4),
                "by_status": by_status, "cited_docs": cited}

    def to_dict(self):
        return {"summary": self.summary(),
                "claims": [c.to_dict() for c in self.claims]}


def overlap_ratio(claim, doc_text):
    claim_words = set(content_words(claim))
    if not claim_words:
        return 0.0
    doc_words = set(content_words(doc_text))
    return len(claim_words & doc_words) / len(claim_words)


def check_answer(answer, documents, threshold=0.35):
    """documents: dict doc_id -> text. Returns a CheckReport."""
    if not isinstance(answer, str) or not answer.strip():
        raise ValidationError("answer must be a non-empty string")
    if not (0.0 <= threshold <= 1.0):
        raise ValidationError("threshold must be between 0 and 1")
    report = CheckReport()
    for claim in split_claims(answer):
        cited = list(dict.fromkeys(parse_citations(claim)))  # dedupe, keep order
        if not cited:
            report.claims.append(ClaimResult(claim, [], "uncited", 0.0,
                                             "no citation on this claim"))
            continue
        missing = [c for c in cited if c not in documents]
        if missing:
            report.claims.append(ClaimResult(claim, cited, "missing_doc", 0.0,
                                             f"cited doc(s) do not exist: {missing}"))
            continue
        cited_text = "\n".join(documents[c] for c in cited)
        claim_words = set(content_words(claim))
        doc_words = set(content_words(cited_text))
        missing_words = sorted(claim_words - doc_words)
        overlap = (len(claim_words & doc_words) / len(claim_words)
                   if claim_words else 0.0)
        numbers = claim_numbers(claim)
        cited_numbers = claim_numbers(cited_text)
        if numbers and not numbers <= cited_numbers:
            report.claims.append(ClaimResult(
                claim, cited, "unsupported", round(overlap, 3),
                f"number(s) {sorted(numbers - cited_numbers)} not in cited doc",
                missing_words))
            continue
        shared = claim_words & doc_words
        claim_negates = _negates_shared_word(claim, shared)
        doc_negates = _negates_shared_word(cited_text, shared)
        if claim_negates != doc_negates:
            which = "claim negates but cited doc does not" if claim_negates \
                else "cited doc negates but claim does not"
            report.claims.append(ClaimResult(
                claim, cited, "unsupported", round(overlap, 3),
                f"negation mismatch: {which}", missing_words))
            continue
        if overlap >= threshold:
            report.claims.append(ClaimResult(
                claim, cited, "supported", round(overlap, 3),
                f"overlap {overlap:.2f} >= {threshold}", missing_words))
        else:
            report.claims.append(ClaimResult(
                claim, cited, "unsupported", round(overlap, 3),
                f"overlap {overlap:.2f} < {threshold}", missing_words))
    return report


def evaluate_fixture(fixture, documents, threshold=0.35):
    """fixture: list of (answer, expected_supported_bool) single-claim answers.
    Returns precision/recall for the 'supported' verdict against the labels."""
    if not fixture:
        raise ValidationError("fixture must contain at least one labelled claim")
    tp = fp = fn = tn = 0
    for answer, expected in fixture:
        predicted = check_answer(answer, documents, threshold).claims[0].status == "supported"
        if predicted and expected:
            tp += 1
        elif predicted and not expected:
            fp += 1
        elif not predicted and expected:
            fn += 1
        else:
            tn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": round(precision, 3), "recall": round(recall, 3),
            "accuracy": round((tp + tn) / len(fixture), 3) if fixture else 0.0}
