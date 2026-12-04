"""Command line: python3 -m spendquery "how much did I spend on food last month"."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from .answer import answer, categories, load_expenses
from .parse import parse

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "expenses.csv"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="spendquery",
        description="Ask plain-English questions about a CSV of your spending. No internet, no API key.",
    )
    parser.add_argument("question", nargs="*", help='your question, e.g. "how much did I spend on food in November"')
    parser.add_argument("--file", default=str(DEFAULT_DATA), help="CSV of expenses (default: %(default)s)")
    parser.add_argument(
        "--today",
        help='pretend today is this date, YYYY-MM-DD (useful for demos and tests of "last month")',
    )
    args = parser.parse_args(argv)

    if not args.question:
        parser.print_help()
        return 0

    today = date.today()
    if args.today:
        try:
            today = date.fromisoformat(args.today)
        except ValueError:
            print(f"error: --today should look like 2026-11-30, got {args.today!r}", file=sys.stderr)
            return 2

    try:
        expenses = load_expenses(args.file)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    query = parse(" ".join(args.question), categories(expenses), today=today)
    print(answer(query, expenses))
    return 0
