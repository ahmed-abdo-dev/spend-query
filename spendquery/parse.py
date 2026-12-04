"""Turn a plain-English question into a small structured request.

This is a rule-based parser: it uses regular expressions, not an AI model, so it
runs offline with no API key and always gives the same answer for the same
question. The job it does (understand a sentence, turn it into fields the rest of
the program can use) is the same job an LLM call would do; `README.md` explains
where a real model would plug in.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Iterable

MONTH_NAMES = {
    "january": 1, "jan": 1,
    "february": 2, "feb": 2,
    "march": 3, "mar": 3,
    "april": 4, "apr": 4,
    "may": 5,
    "june": 6, "jun": 6,
    "july": 7, "jul": 7,
    "august": 8, "aug": 8,
    "september": 9, "sep": 9, "sept": 9,
    "october": 10, "oct": 10,
    "november": 11, "nov": 11,
    "december": 12, "dec": 12,
}

# Words that can follow "on" or "in" without being a category:
# "how much did I spend on my food", "what did I spend the most on in November".
NOT_CATEGORIES = {
    "my", "the", "a", "an", "it", "this", "that", "these", "those", "all", "everything",
    "in", "at", "for", "on", "of", "and", "or", "so", "far", "overall", "total",
    "last", "this", "month", "year", "today", "week", "average", "per", "day",
}


@dataclass
class Query:
    """What the user asked for, in a form the rest of the program can use."""

    intent: str = "total"  # total | top_categories | top_expenses | list | help | unknown
    category: str | None = None
    year: int | None = None
    month: int | None = None
    limit: int = 5
    raw: str = ""
    error: str | None = None


def _normalize(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[?!.,;]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _previous_month(today: date) -> tuple[int, int]:
    if today.month == 1:
        return today.year - 1, 12
    return today.year, today.month - 1


def parse(text: str, categories: Iterable[str], today: date | None = None) -> Query:
    """Read one question and return a Query.

    `categories` is the list of categories found in the data, so the parser only
    recognises words that actually exist in the file.
    """
    today = today or date.today()
    query = Query(raw=text)
    words = _normalize(text)

    if not words or words in {"help", "how does this work", "what can i ask"}:
        query.intent = "help"
        return query

    # How many rows to show: "top 3 expenses"
    limit_match = re.search(r"\btop\s+(\d+)\b", words)
    if limit_match:
        query.limit = max(1, min(50, int(limit_match.group(1))))

    # Category
    for category in sorted((c.lower() for c in categories), key=len, reverse=True):
        if re.search(rf"\b{re.escape(category)}s?\b", words):
            query.category = category
            break

    # Time: "2026-11", "November 2026", "last month", "in 2026"
    iso_match = re.search(r"\b(20\d{2})-(\d{1,2})\b", words)
    if iso_match:
        query.year, query.month = int(iso_match.group(1)), int(iso_match.group(2))
    else:
        year_match = re.search(r"\b(20\d{2})\b", words)
        if year_match:
            query.year = int(year_match.group(1))
        for name, number in MONTH_NAMES.items():
            if re.search(rf"\b{name}\b", words):
                query.month = number
                break
        if "last month" in words:
            query.year, query.month = _previous_month(today)
        elif "this month" in words:
            query.year, query.month = today.year, today.month

    if query.month is not None and not 1 <= query.month <= 12:
        query.intent = "unknown"
        query.error = f"there is no month number {query.month} (months are 1 to 12)."
        return query

    # Intent
    if re.search(r"\b(top|biggest|largest|most expensive)\b.*\bexpenses?\b", words):
        query.intent = "top_expenses"
    elif re.search(r"most on|which category|biggest category|breakdown|by category|per category|where .* money go", words):
        query.intent = "top_categories"
    elif re.search(r"^(list|show)\b|\bshow (me )?(all|every)\b|\ball expenses\b", words):
        query.intent = "list"
    else:
        query.intent = "total"

    # "how much did I spend on rent" where "rent" is not in the data
    if query.category is None and query.intent in {"total", "list"}:
        unknown = re.search(r"\bon\s+([a-z]+)\b", words)
        word = unknown.group(1) if unknown else None
        if word and word not in NOT_CATEGORIES and word not in MONTH_NAMES and not word.isdigit():
            query.intent = "unknown"
            query.error = (
                f"'{word}' is not a category in your file. "
                f"Known categories: {', '.join(sorted(categories))}."
            )

    return query
