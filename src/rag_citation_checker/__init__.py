"""Citation checker for RAG answers. Pure text overlap, no LLM judge."""
from .checker import (CheckReport, ClaimResult, check_answer, evaluate_fixture,
                      parse_citations, split_claims)
__all__ = ["CheckReport","ClaimResult","check_answer","evaluate_fixture","parse_citations","split_claims"]
