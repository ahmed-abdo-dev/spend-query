"""Tests for the question parser. Run from spend-query/:
python3 -m unittest discover -s tests -v
"""

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from spendquery.parse import parse

CATEGORIES = ["food", "transport", "bills", "shopping", "health", "fun"]
TODAY = date(2026, 12, 5)


def ask(question, today=TODAY):
    return parse(question, CATEGORIES, today=today)


class IntentTests(unittest.TestCase):
    def test_plain_question_is_a_total(self):
        query = ask("how much did I spend in total")
        self.assertEqual(query.intent, "total")
        self.assertIsNone(query.category)
        self.assertIsNone(query.month)

    def test_most_on_is_a_category_ranking(self):
        self.assertEqual(ask("what did I spend the most on").intent, "top_categories")
        self.assertEqual(ask("which category costs me the most").intent, "top_categories")

    def test_top_expenses(self):
        query = ask("show my top 3 expenses")
        self.assertEqual(query.intent, "top_expenses")
        self.assertEqual(query.limit, 3)

    def test_list(self):
        self.assertEqual(ask("list all expenses").intent, "list")
        self.assertEqual(ask("show me every expense in November").intent, "list")

    def test_help(self):
        self.assertEqual(ask("help").intent, "help")
        self.assertEqual(ask("").intent, "help")


class CategoryTests(unittest.TestCase):
    def test_finds_category(self):
        self.assertEqual(ask("how much did I spend on food").category, "food")

    def test_category_inside_a_longer_question(self):
        self.assertEqual(ask("How much did I spend on transport in November?").category, "transport")

    def test_plural_category(self):
        self.assertEqual(ask("how much did I spend on bills").category, "bills")

    def test_unknown_category_is_reported(self):
        query = ask("how much did I spend on rent")
        self.assertEqual(query.intent, "unknown")
        self.assertIn("rent", query.error)
        self.assertIn("food", query.error)

    def test_ranking_question_keeps_its_intent(self):
        query = ask("what did I spend the most on in November 2026")
        self.assertEqual(query.intent, "top_categories")
        self.assertEqual((query.month, query.year), (11, 2026))
        self.assertIsNone(query.error)

    def test_list_question_keeps_its_intent(self):
        query = ask("list all expenses on transport")
        self.assertEqual(query.intent, "list")
        self.assertEqual(query.category, "transport")

    def test_pronoun_after_on_is_not_a_category(self):
        query = ask("how much did I spend on my food")
        self.assertEqual(query.category, "food")
        self.assertEqual(query.intent, "total")


class TimeTests(unittest.TestCase):
    def test_month_name(self):
        query = ask("how much did I spend on food in November")
        self.assertEqual((query.month, query.year), (11, None))

    def test_month_and_year(self):
        query = ask("how much did I spend in November 2026")
        self.assertEqual((query.month, query.year), (11, 2026))

    def test_year_month_form(self):
        query = ask("how much did I spend in 2026-10")
        self.assertEqual((query.month, query.year), (10, 2026))

    def test_year_only(self):
        query = ask("how much did I spend in 2026")
        self.assertEqual((query.month, query.year), (None, 2026))

    def test_last_month_crosses_the_year_boundary(self):
        query = ask("how much did I spend last month", today=date(2026, 1, 15))
        self.assertEqual((query.month, query.year), (12, 2025))

    def test_last_month_in_december(self):
        query = ask("how much did I spend last month", today=TODAY)
        self.assertEqual((query.month, query.year), (11, 2026))

    def test_this_month(self):
        query = ask("how much did I spend this month", today=TODAY)
        self.assertEqual((query.month, query.year), (12, 2026))

    def test_impossible_month_number(self):
        query = ask("how much did I spend in 2026-13")
        self.assertEqual(query.intent, "unknown")
        self.assertIn("13", query.error)


if __name__ == "__main__":
    unittest.main()
