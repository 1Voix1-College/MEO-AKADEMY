import json
import unittest
import uuid
from datetime import date
from pathlib import Path

from expense_tracker.core import ExpenseBook, ValidationError, make_expense, parse_date


class ExpenseValidationTests(unittest.TestCase):
    def test_make_expense_accepts_valid_values(self):
        expense = make_expense("120.50", "Food", "2026-04-27")

        self.assertEqual(expense.amount, 120.50)
        self.assertEqual(expense.category, "Food")
        self.assertEqual(expense.date, date(2026, 4, 27))

    def test_amount_must_be_positive(self):
        with self.assertRaises(ValidationError):
            make_expense("0", "Food", "2026-04-27")

    def test_category_is_required(self):
        with self.assertRaises(ValidationError):
            make_expense("10", "   ", "2026-04-27")

    def test_date_must_use_iso_format(self):
        with self.assertRaises(ValidationError):
            parse_date("27.04.2026")


class ExpenseBookTests(unittest.TestCase):
    def setUp(self):
        self.book = ExpenseBook()
        self.book.add("100", "Food", "2026-04-01")
        self.book.add("45.25", "Transport", "2026-04-02")
        self.book.add("90", "Food", "2026-05-05")

    def test_filter_by_category(self):
        expenses = self.book.filter(category="food")

        self.assertEqual(len(expenses), 2)
        self.assertTrue(all(expense.category == "Food" for expense in expenses))

    def test_filter_by_date_period(self):
        expenses = self.book.filter(
            start_date=date(2026, 4, 1),
            end_date=date(2026, 4, 30),
        )

        self.assertEqual(len(expenses), 2)

    def test_total_uses_filters(self):
        total = self.book.total(
            category="Food",
            start_date=date(2026, 4, 1),
            end_date=date(2026, 4, 30),
        )

        self.assertEqual(total, 100)

    def test_remove_expense(self):
        expense = self.book.expenses[0]

        self.book.remove(expense)

        self.assertEqual(len(self.book.expenses), 2)
        self.assertNotIn(expense, self.book.expenses)

    def test_json_round_trip(self):
        path = Path(f"test-expenses-{uuid.uuid4().hex}.json")
        try:
            self.book.save_json(path)
            loaded = ExpenseBook.load_json(path)
        finally:
            path.unlink(missing_ok=True)

        self.assertEqual(loaded.expenses, self.book.expenses)

    def test_invalid_json_shape_is_rejected(self):
        path = Path(f"test-expenses-{uuid.uuid4().hex}.json")
        try:
            path.write_text(json.dumps({"amount": 10}), encoding="utf-8")

            with self.assertRaises(ValidationError):
                ExpenseBook.load_json(path)
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
