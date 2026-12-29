"""Parse [doc:id] citations, verify the docs exist, and check that each claim
sentence is actually supported by the text it cites.

Support is measured as content-word overlap: the fraction of a claim's
meaningful words that appear in the cited document. It is a cheap, explainable
signal, not semantic proof, and the README says so.
"""
import re
from dataclasses import dataclass, field

CITATION_RE = re.compile(r"\[doc:([A-Za-z0-9_-]+)\]")
STOPWORDS = set("the a an and or of to in is are was were be been it its this that "
                "with for on as at by from has have had not but".split())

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
    return [_stem(w) for w in words if w not in STOPWORDS and len(w) > 2]

def claim_numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", CITATION_RE.sub("", text)))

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
    overlap: float       # best content-word overlap against a cited doc
    detail: str

@dataclass
class CheckReport:
    claims: list = field(default_factory=list)
    @property
    def total(self): return len(self.claims)
    @property
    def supported(self): return sum(1 for c in self.claims if c.status == "supported")
    @property
    def flagged(self): return [c for c in self.claims if c.status != "supported"]
    @property
    def support_rate(self): return self.supported / self.total if self.total else 0.0

def overlap_ratio(claim, doc_text):
    claim_words = set(content_words(claim))
    if not claim_words:
        return 0.0
    doc_words = set(content_words(doc_text))
    return len(claim_words & doc_words) / len(claim_words)

def check_answer(answer, documents, threshold=0.35):
    """documents: dict doc_id -> text. Returns a CheckReport."""
    report = CheckReport()
    for claim in split_claims(answer):
        cited = parse_citations(claim)
        if not cited:
            report.claims.append(ClaimResult(claim, [], "uncited", 0.0,
                                             "no citation on this claim"))
            continue
        missing = [c for c in cited if c not in documents]
        if missing:
            report.claims.append(ClaimResult(claim, cited, "missing_doc", 0.0,
                                             f"cited doc(s) do not exist: {missing}"))
            continue
        numbers = claim_numbers(claim)
        cited_numbers = set().union(*(claim_numbers(documents[c]) for c in cited))
        if numbers and not numbers <= cited_numbers:
            report.claims.append(ClaimResult(
                claim, cited, "unsupported", 0.0,
                f"number(s) {sorted(numbers - cited_numbers)} not in cited doc"))
            continue
        best = max(overlap_ratio(claim, documents[c]) for c in cited)
        if best >= threshold:
            report.claims.append(ClaimResult(claim, cited, "supported", round(best, 3),
                                             f"overlap {best:.2f} >= {threshold}"))
        else:
            report.claims.append(ClaimResult(claim, cited, "unsupported", round(best, 3),
                                             f"overlap {best:.2f} < {threshold}"))
    return report

def evaluate_fixture(fixture, documents, threshold=0.35):
    """fixture: list of (answer, expected_supported_bool) single-claim answers.
    Returns precision/recall for the 'supported' verdict against the labels."""
    tp = fp = fn = tn = 0
    for answer, expected in fixture:
        predicted = check_answer(answer, documents, threshold).claims[0].status == "supported"
        if predicted and expected: tp += 1
        elif predicted and not expected: fp += 1
        elif not predicted and expected: fn += 1
        else: tn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": round(precision, 3), "recall": round(recall, 3),
            "accuracy": round((tp + tn) / len(fixture), 3) if fixture else 0.0}
