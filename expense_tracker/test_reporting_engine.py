"""Automated tests for financial reporting calculations."""

import unittest
from datetime import date
from decimal import Decimal

from expense_tracker.reporting_engine import (
    calculate_summary,
    parse_amount,
    parse_date,
)


class TestReportingEngine(unittest.TestCase):

    def setUp(self):
        self.income = [
            {
                "income_date": "2026-12-01",
                "income_category": "Salary",
                "amount": "50000.25",
                "status": "Received",
            },
            {
                "income_date": "2026-12-15",
                "income_category": "Freelance",
                "amount": "15000.50",
                "status": "Received",
            },
        ]

        self.expenses = [
            {
                "expense_date": "2026-12-05",
                "expense_category": "Rent",
                "amount": "15000.10",
                "status": "Paid",
            },
            {
                "expense_date": "2026-12-10",
                "expense_category": "Food",
                "amount": "5000.20",
                "status": "Paid",
            },
        ]

    def summary(self, **filters):
        return calculate_summary(
            self.income,
            self.expenses,
            "2026-12-01",
            "2026-12-31",
            **filters,
        )

    def test_total_income(self):
        self.assertEqual(
            Decimal(self.summary()["total_income"]),
            Decimal("65000.75"),
        )

    def test_total_expense(self):
        self.assertEqual(
            Decimal(self.summary()["total_expense"]),
            Decimal("20000.30"),
        )

    def test_net_cash_flow(self):
        self.assertEqual(
            Decimal(self.summary()["net_cash_flow"]),
            Decimal("45000.45"),
        )

    def test_transaction_counts(self):
        result = self.summary()
        self.assertEqual(result["income_count"], 2)
        self.assertEqual(result["expense_count"], 2)

    def test_excluded_statuses(self):
        for status in ("Draft", "Cancelled"):
            self.income.append({
                **self.income[0], "status": status
            })
            self.expenses.append({
                **self.expenses[0], "status": status
            })

        result = self.summary()
        self.assertEqual(result["income_count"], 2)
        self.assertEqual(result["expense_count"], 2)

    def test_income_category(self):
        result = self.summary(income_category="Salary")
        self.assertEqual(
            Decimal(result["total_income"]),
            Decimal("50000.25"),
        )

    def test_expense_category(self):
        result = self.summary(expense_category="Food")
        self.assertEqual(
            Decimal(result["total_expense"]),
            Decimal("5000.20"),
        )

    def test_date_range_filtering(self):
        self.income.append({
            **self.income[0],
            "income_date": "2026-11-01",
        })
        self.assertEqual(self.summary()["income_count"], 2)

    def test_inclusive_date_boundaries(self):
        self.income[0]["income_date"] = "2026-12-01"
        self.income[1]["income_date"] = "2026-12-31"
        self.assertEqual(self.summary()["income_count"], 2)

    def test_monthly_grouping(self):
        result = self.summary()
        self.assertEqual(len(result["monthly_summary"]), 1)
        self.assertEqual(
            result["monthly_summary"][0]["month"],
            "2026-12",
        )

    def test_multiple_months(self):
        self.income[0]["income_date"] = "2026-11-01"

        result = calculate_summary(
            self.income,
            self.expenses,
            "2026-11-01",
            "2026-12-31",
        )

        self.assertEqual(
            [row["month"] for row in result["monthly_summary"]],
            ["2026-11", "2026-12"],
        )

    def test_empty_dataset(self):
        result = calculate_summary(
            [], [], "2026-12-01", "2026-12-31"
        )
        self.assertEqual(Decimal(result["net_cash_flow"]), 0)
        self.assertEqual(result["monthly_summary"], [])

    def test_negative_cash_flow(self):
        self.income = []
        self.assertEqual(
            Decimal(self.summary()["net_cash_flow"]),
            Decimal("-20000.30"),
        )

    def test_invalid_date_range(self):
        with self.assertRaises(ValueError):
            calculate_summary(
                [], [], "2026-12-31", "2026-12-01"
            )

    def test_invalid_dates(self):
        for value in (
            None, "", "invalid", "2026-02-30",
            "20261201", "2026-1-1",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_date(value)

    def test_date_object(self):
        value = date(2026, 12, 1)
        self.assertEqual(parse_date(value), value)

    def test_invalid_amounts(self):
        for value in (
            None, "", "invalid", "NaN", "Infinity",
            "-Infinity", "0", "-100", True,
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_amount(value)

    def test_decimal_precision(self):
        self.income[0]["amount"] = "0.1"
        self.income[1]["amount"] = "0.2"

        self.assertEqual(
            Decimal(self.summary()["total_income"]),
            Decimal("0.3"),
        )


if __name__ == "__main__":
    unittest.main()
