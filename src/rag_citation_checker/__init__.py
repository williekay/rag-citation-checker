"""Citation checker for RAG answers. Pure text overlap, no LLM judge."""
from .checker import (
    CheckReport, ClaimResult, check_answer, claim_numbers, evaluate_fixture,
    has_negation, overlap_ratio, parse_citations, split_claims,
)
from .config import Settings
from .errors import CheckerError, ValidationError
from .service import CheckerService
from .storage import CheckerRepository

__all__ = [
    "CheckReport", "ClaimResult", "check_answer", "evaluate_fixture",
    "parse_citations", "split_claims", "overlap_ratio", "claim_numbers",
    "has_negation", "CheckerService", "CheckerRepository", "Settings",
    "CheckerError", "ValidationError",
]
__version__ = "0.2.0"
