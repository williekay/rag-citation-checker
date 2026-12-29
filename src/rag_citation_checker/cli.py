"""CLI: seed synthetic docs, add documents, check answers, inspect history.

`check --strict` exits 1 when any claim is flagged, for use as a CI gate
on generated answers.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from .config import Settings
from .demo import run_demo
from .errors import CheckerError, ValidationError
from .service import CheckerService
from .storage import CheckerRepository


def main(argv=None):
    parser = argparse.ArgumentParser(prog="rag-citation-checker")
    parser.add_argument("--db", default=None)
    parser.add_argument("--json", action="store_true")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("demo")
    sub.add_parser("seed", help="store the synthetic fixture documents")
    add = sub.add_parser("add-doc")
    add.add_argument("doc_id")
    add.add_argument("text", nargs="?", help="document text, or use --file")
    add.add_argument("--file", default=None)
    listing = sub.add_parser("list-docs")
    listing.add_argument("--limit", type=int, default=50)
    listing.add_argument("--offset", type=int, default=0)
    listing.add_argument("--search", default=None)
    show = sub.add_parser("show-doc")
    show.add_argument("doc_id")
    delete = sub.add_parser("delete-doc")
    delete.add_argument("doc_id")
    check = sub.add_parser("check")
    check.add_argument("--answer", default=None)
    check.add_argument("--file", default=None, help="read the answer from a file")
    check.add_argument("--threshold", type=float, default=None)
    check.add_argument("--strict", action="store_true",
                       help="exit 1 if any claim is flagged")
    check.add_argument("--no-store", action="store_true")
    evaluate = sub.add_parser("evaluate")
    evaluate.add_argument("--threshold", type=float, default=None)
    history = sub.add_parser("history")
    history.add_argument("--limit", type=int, default=20)
    history.add_argument("--offset", type=int, default=0)
    history.add_argument("--min-support-rate", type=float, default=None)
    show_check = sub.add_parser("show-check")
    show_check.add_argument("check_id", type=int)
    sub.add_parser("stats")
    sub.add_parser("health")

    args = parser.parse_args(argv)
    if args.command is None or args.command == "demo":
        run_demo()
        return 0
    settings = Settings.from_env()
    if args.db:
        settings = Settings(database_path=args.db, threshold=settings.threshold,
                            log_level=settings.log_level)
    service = CheckerService(settings=settings,
                             repository=CheckerRepository(settings.database_path))
    try:
        if args.command == "seed":
            print(json.dumps({"created": service.seed_fixture()}, indent=2))
        elif args.command == "add-doc":
            text = pathlib.Path(args.file).read_text(encoding="utf-8") \
                if args.file else args.text
            if not text:
                raise ValidationError("provide document text or --file")
            print(json.dumps(service.add_document(args.doc_id, text), indent=2))
        elif args.command == "list-docs":
            print(json.dumps(service.repository.list_documents(
                args.limit, args.offset, args.search), indent=2))
        elif args.command == "show-doc":
            print(json.dumps(service.repository.get_document(args.doc_id), indent=2))
        elif args.command == "delete-doc":
            print(json.dumps({"doc_id": args.doc_id,
                              "deleted": service.repository.delete_document(args.doc_id)},
                             indent=2))
        elif args.command == "check":
            answer = pathlib.Path(args.file).read_text(encoding="utf-8") \
                if args.file else args.answer
            if not answer:
                raise ValidationError("provide --answer or --file")
            check_id, report = service.check(
                answer, threshold=args.threshold, store=not args.no_store)
            payload = {"check_id": check_id, **report.to_dict()}
            if args.json:
                print(json.dumps(payload, indent=2))
            else:
                for claim in report.claims:
                    print(f"[{claim.status:>11}] overlap={claim.overlap:.2f} "
                          f"{claim.claim}  ({claim.detail})")
                print(f"{report.supported}/{report.total} supported "
                      f"({report.support_rate:.1%}), "
                      f"{len(report.flagged)} flagged")
            return 1 if args.strict and report.flagged else 0
        elif args.command == "evaluate":
            print(json.dumps(service.evaluate(args.threshold), indent=2))
        elif args.command == "history":
            print(json.dumps(service.repository.list_checks(
                args.limit, args.offset, args.min_support_rate), indent=2))
        elif args.command == "show-check":
            print(json.dumps(service.repository.get_check(args.check_id), indent=2))
        elif args.command == "stats":
            print(json.dumps(service.stats(), indent=2))
        elif args.command == "health":
            print(json.dumps(service.health(), indent=2))
    except CheckerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
