"""Load the expense CSV and answer a parsed Query in plain text."""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .parse import Query

CURRENCY = "EGP"  # change this if your file is in another currency

MONTH_NAMES_FULL = {
    1: "January", 2: "February", 3: "March", 4: "April", 5: "May", 6: "June",
    7: "July", 8: "August", 9: "September", 10: "October", 11: "November", 12: "December",
}

REQUIRED_COLUMNS = ("date", "description", "category", "amount")


@dataclass(frozen=True)
class Expense:
    date: date
    description: str
    category: str
    amount: Decimal


def load_expenses(path: str | Path) -> list[Expense]:
    """Read the CSV. Dates are YYYY-MM-DD, amounts are plain numbers."""
    expenses: list[Expense] = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = set(REQUIRED_COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path} is missing the column(s): {', '.join(sorted(missing))}")
        for line_number, row in enumerate(reader, start=2):
            try:
                when = date.fromisoformat(row["date"].strip())
                amount = Decimal(row["amount"].strip())
            except (ValueError, InvalidOperation) as exc:
                raise ValueError(f"{path} line {line_number}: {exc}") from exc
            expenses.append(
                Expense(
                    date=when,
                    description=row["description"].strip(),
                    category=row["category"].strip().lower(),
                    amount=amount,
                )
            )
    return expenses


def categories(expenses: list[Expense]) -> list[str]:
    return sorted({expense.category for expense in expenses})


def money(amount: Decimal) -> str:
    return f"{amount:,.2f} {CURRENCY}"


def period_label(query: Query) -> str:
    """A phrase that reads correctly inside a sentence: "in November 2026", "overall"."""
    if query.month and query.year:
        return f"in {MONTH_NAMES_FULL[query.month]} {query.year}"
    if query.month:
        return f"in {MONTH_NAMES_FULL[query.month]} (all years)"
    if query.year:
        return f"in {query.year}"
    return "overall"


def filter_expenses(expenses: list[Expense], query: Query) -> list[Expense]:
    rows = expenses
    if query.category:
        rows = [expense for expense in rows if expense.category == query.category]
    if query.year:
        rows = [expense for expense in rows if expense.date.year == query.year]
    if query.month:
        rows = [expense for expense in rows if expense.date.month == query.month]
    return rows


def _plural(count: int, word: str = "expense") -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def help_text(categories_in_data: list[str]) -> str:
    return "\n".join(
        [
            "Ask a question about your spending file. Examples:",
            '  "how much did I spend in total"',
            '  "how much did I spend on food in November"',
            '  "how much did I spend last month"',
            '  "what did I spend the most on in 2026-11"',
            '  "top 3 expenses in November"',
            '  "list all expenses on transport"',
            "",
            f"Categories in your file: {', '.join(categories_in_data)}",
            'You can also name a month ("November"), a month and year ("November 2026"),',
            'a year ("2026"), "2026-11", "last month" or "this month".',
        ]
    )


def answer(query: Query, expenses: list[Expense]) -> str:
    if query.intent == "help":
        return help_text(categories(expenses))
    if query.intent == "unknown":
        return f"Sorry, I could not answer that: {query.error}\nAsk \"help\" to see example questions."

    rows = filter_expenses(expenses, query)
    period = period_label(query)
    about = f" on {query.category}" if query.category else ""

    if not rows:
        return f"No expenses found{about} {period}."

    if query.intent == "total":
        total = sum((expense.amount for expense in rows), Decimal("0"))
        return f"You spent {money(total)}{about} {period}. {_plural(len(rows)).capitalize()}."

    if query.intent == "top_categories":
        totals: dict[str, list] = defaultdict(lambda: [Decimal("0"), 0])
        for expense in rows:
            totals[expense.category][0] += expense.amount
            totals[expense.category][1] += 1
        ranked = sorted(totals.items(), key=lambda item: item[1][0], reverse=True)
        lines = [f"Spending{about} {period}, by category:"]
        for position, (category, (amount, count)) in enumerate(ranked[: query.limit], start=1):
            lines.append(f"  {position}. {category:<12} {money(amount):>14}  ({_plural(count)})")
        return "\n".join(lines)

    if query.intent == "top_expenses":
        ranked_rows = sorted(rows, key=lambda expense: expense.amount, reverse=True)[: query.limit]
        lines = [f"Biggest expenses{about} {period}:"]
        for position, expense in enumerate(ranked_rows, start=1):
            lines.append(
                f"  {position}. {expense.date.isoformat()}  {expense.description}"
                f"  {money(expense.amount)}  ({expense.category})"
            )
        return "\n".join(lines)

    # list
    lines = [f"All expenses{about} {period}:"]
    for expense in sorted(rows, key=lambda expense: expense.date):
        lines.append(
            f"  {expense.date.isoformat()}  {expense.description}"
            f"  {money(expense.amount)}  ({expense.category})"
        )
    total = sum((expense.amount for expense in rows), Decimal("0"))
    lines.append(f"\n{_plural(len(rows))}, {money(total)} in total.")
    return "\n".join(lines)
