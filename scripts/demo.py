"""Offline demo on the synthetic fixture."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from rag_citation_checker.demo import run_demo

if __name__ == "__main__":
    run_demo()
