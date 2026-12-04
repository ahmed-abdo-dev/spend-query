"""Tests for loading the CSV and answering questions."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from spendquery.answer import Expense, answer, categories, load_expenses, money
from spendquery.cli import main
from spendquery.parse import parse

CATEGORIES = ["food", "transport", "bills", "shopping", "health", "fun"]
TODAY = date(2026, 12, 5)

EXPENSES = [
    Expense(date(2026, 11, 2), "koshary", "food", Decimal("50.00")),
    Expense(date(2026, 11, 6), "dentist", "health", Decimal("600.00")),
    Expense(date(2026, 11, 12), "bus to Cairo", "transport", Decimal("120.00")),
    Expense(date(2026, 11, 15), "phone bill", "bills", Decimal("150.00")),
    Expense(date(2026, 11, 19), "Python book", "shopping", Decimal("380.00")),
    Expense(date(2026, 10, 2), "koshary", "food", Decimal("45.00")),
]


def ask(question):
    return answer(parse(question, CATEGORIES, today=TODAY), EXPENSES)


class TotalTests(unittest.TestCase):
    def test_total_for_one_month(self):
        text = ask("how much did I spend in November 2026")
        self.assertIn("1,300.00 EGP", text)  # 50 + 600 + 120 + 150 + 380
        self.assertIn("5 expenses", text)

    def test_total_for_a_category(self):
        text = ask("how much did I spend on food")
        self.assertIn("95.00 EGP", text)
        self.assertIn("on food", text)
        self.assertIn("overall", text)
        self.assertIn("2 expenses", text)

    def test_total_across_all_time(self):
        self.assertIn("1,345.00 EGP", ask("how much did I spend in total"))

    def test_month_without_year_says_all_years(self):
        self.assertIn("November (all years)", ask("how much did I spend in November"))

    def test_empty_period(self):
        text = ask("how much did I spend in March 2026")
        self.assertEqual(text, "No expenses found in March 2026.")


class RankingTests(unittest.TestCase):
    def test_categories_are_ranked_by_amount(self):
        lines = ask("what did I spend the most on in November 2026").splitlines()
        self.assertIn("by category", lines[0])
        self.assertIn("health", lines[1])
        self.assertIn("600.00 EGP", lines[1])
        self.assertIn("shopping", lines[2])

    def test_top_expenses_respects_the_limit(self):
        lines = ask("top 2 expenses in November 2026").splitlines()
        self.assertEqual(len(lines), 3)  # title + 2 rows
        self.assertIn("dentist", lines[1])
        self.assertIn("Python book", lines[2])


class ListTests(unittest.TestCase):
    def test_list_is_sorted_by_date_and_totalled(self):
        lines = ask("list all expenses on food").splitlines()
        self.assertIn("2026-10-02", lines[1])
        self.assertIn("2026-11-02", lines[2])
        self.assertIn("2 expenses, 95.00 EGP in total.", lines[-1])


class HelpAndErrorTests(unittest.TestCase):
    def test_help_lists_categories(self):
        text = ask("help")
        self.assertIn("how much did I spend on food in November", text)
        self.assertIn("transport", text)

    def test_unknown_question_explains_itself(self):
        text = ask("how much did I spend on rent")
        self.assertIn("could not answer", text)
        self.assertIn("rent", text)


class LoadTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "expenses.csv"

    def test_loads_rows(self):
        self.path.write_text(
            "date,description,category,amount\n2026-11-02,koshary,Food,50.5\n",
            encoding="utf-8",
        )
        rows = load_expenses(self.path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].category, "food")
        self.assertEqual(rows[0].amount, Decimal("50.5"))
        self.assertEqual(rows[0].date, date(2026, 11, 2))

    def test_missing_column_is_an_error(self):
        self.path.write_text("date,description,amount\n2026-11-02,koshary,50\n", encoding="utf-8")
        with self.assertRaises(ValueError) as caught:
            load_expenses(self.path)
        self.assertIn("category", str(caught.exception))

    def test_bad_date_names_the_line(self):
        self.path.write_text(
            "date,description,category,amount\n2026-11-02,koshary,food,50\n02/11/2026,tea,food,5\n",
            encoding="utf-8",
        )
        with self.assertRaises(ValueError) as caught:
            load_expenses(self.path)
        self.assertIn("line 3", str(caught.exception))

    def test_categories_are_sorted_and_unique(self):
        self.assertEqual(categories(EXPENSES), ["bills", "food", "health", "shopping", "transport"])

    def test_money_format(self):
        self.assertEqual(money(Decimal("1234.5")), "1,234.50 EGP")


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "expenses.csv"
        self.path.write_text(
            "date,description,category,amount\n"
            "2026-11-02,koshary,food,50\n"
            "2026-11-06,dentist,health,600\n"
            "2026-12-01,coffee,fun,65\n",
            encoding="utf-8",
        )

    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--file", str(self.path), *args])
        return code, out.getvalue()

    def test_answers_a_question(self):
        code, text = self.run_cli("how much did I spend on food", "--today", "2026-12-05")
        self.assertEqual(code, 0)
        self.assertIn("50.00 EGP", text)

    def test_last_month_uses_today(self):
        code, text = self.run_cli("how much did I spend last month", "--today", "2026-12-05")
        self.assertEqual(code, 0)
        self.assertIn("November 2026", text)
        self.assertIn("650.00 EGP", text)

    def test_bad_today_is_rejected(self):
        with redirect_stdout(io.StringIO()):
            code = main(["--file", str(self.path), "how much", "--today", "yesterday"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
