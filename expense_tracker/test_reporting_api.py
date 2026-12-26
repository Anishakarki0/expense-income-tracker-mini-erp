"""Automated tests for financial reporting API."""

import unittest
from decimal import Decimal
from unittest.mock import patch

import frappe

from expense_tracker import reporting_api


class TestReportingAPI(unittest.TestCase):

    def setUp(self):
        patcher = patch.object(reporting_api, "frappe")
        self.mock_frappe = patcher.start()
        self.addCleanup(patcher.stop)

        translation = patch.object(
            reporting_api, "_", side_effect=lambda text: text
        )
        translation.start()
        self.addCleanup(translation.stop)

        self.mock_frappe.PermissionError = frappe.PermissionError
        self.mock_frappe.ValidationError = frappe.ValidationError

        self.mock_frappe.session.user = "test@example.com"
        self.mock_frappe.has_permission.return_value = True
        self.mock_frappe.db.get_default.return_value = "NPR"
        self.mock_frappe.get_list.return_value = []

        def raise_error(message, exc=frappe.ValidationError):
            raise exc(message)

        self.mock_frappe.throw.side_effect = raise_error

        field_patcher = patch.object(
            reporting_api, "require_fields"
        )

        self.mock_require_fields = field_patcher.start()
        self.addCleanup(field_patcher.stop)

    def request(self, **kwargs):
        params = {
            "from_date": "2026-12-01",
            "to_date": "2026-12-31",
        }
        params.update(kwargs)

        return reporting_api.get_financial_summary(**params)

    def test_empty_summary(self):
        result = self.request()
        self.assertEqual(result["currency"], "NPR")
        self.assertEqual(Decimal(result["total_income"]), 0)
        self.assertEqual(Decimal(result["total_expense"]), 0)
        self.assertEqual(Decimal(result["net_cash_flow"]), 0)

    def test_guest_denied(self):
        self.mock_frappe.session.user = "Guest"

        with self.assertRaises(frappe.PermissionError):
            self.request()

        self.mock_frappe.get_list.assert_not_called()

    def test_missing_permissions(self):
        for blocked in (
            ("Income Entry", "read"),
            ("Income Entry", "report"),
            ("Expense Entry", "read"),
            ("Expense Entry", "report"),
        ):
            with self.subTest(blocked=blocked):
                self.mock_frappe.has_permission.side_effect = (
                    lambda dt, perm: (dt, perm) != blocked
                )

                with self.assertRaises(frappe.PermissionError):
                    self.request()

                self.mock_frappe.get_list.assert_not_called()

    def test_required_financial_fields(self):
        self.request()

        calls = self.mock_require_fields.call_args_list

        self.assertEqual(len(calls), 2)

        for call, kind in zip(
            calls, ("income", "expense")
        ):
            self.assertEqual(
                call.args[0],
                kind.title() + " Entry",
            )

            self.assertEqual(
                set(call.args[1]),
                {
                    "name",
                    kind + "_date",
                    kind + "_category",
                    "amount",
                    "status",
                },
            )

            self.assertEqual(call.args[2], "read")

    def test_restricted_financial_fields(self):
        for kind in ("income", "expense"):
            doctype = kind.title() + " Entry"

            for field in (
                "name",
                kind + "_date",
                kind + "_category",
                "amount",
                "status",
            ):
                with self.subTest(
                    doctype=doctype, field=field
                ):
                    def authorize(
                        dt, fields, permission
                    ):
                        if dt == doctype and field in fields:
                            raise frappe.PermissionError(
                                "Restricted financial field"
                            )

                    self.mock_require_fields.side_effect = (
                        authorize
                    )

                    with self.assertRaises(
                        frappe.PermissionError
                    ):
                        self.request()

                    self.mock_frappe.get_list.assert_not_called()

    def test_restricted_category_filter(self):
        def authorize(dt, fields, permission):
            if (
                dt == "Expense Entry"
                and "expense_category" in fields
            ):
                raise frappe.PermissionError(
                    "Restricted category"
                )

        self.mock_require_fields.side_effect = authorize

        with self.assertRaises(frappe.PermissionError):
            self.request(
                income_category="Salary",
                expense_category="Food",
            )

        self.mock_frappe.get_list.assert_not_called()

    def test_invalid_date(self):
        with self.assertRaises(frappe.ValidationError):
            self.request(from_date="invalid")

        self.mock_frappe.get_list.assert_not_called()

    def test_reversed_date_range(self):
        with self.assertRaises(frappe.ValidationError):
            self.request(from_date="2027-01-01")

        self.mock_frappe.get_list.assert_not_called()

    def test_excessive_date_range(self):
        with self.assertRaises(frappe.ValidationError):
            self.request(from_date="2024-01-01")

        self.mock_frappe.get_list.assert_not_called()

    def test_missing_currency(self):
        self.mock_frappe.db.get_default.return_value = None

        with self.assertRaises(frappe.ValidationError):
            self.request()

        self.mock_frappe.get_list.assert_not_called()

    def test_query_status_filters(self):
        self.request()

        calls = self.mock_frappe.get_list.call_args_list
        self.assertEqual(len(calls), 2)

        self.assertEqual(calls[0].args[0], "Income Entry")
        self.assertEqual(
            calls[0].kwargs["filters"]["status"], "Received"
        )

        self.assertEqual(calls[1].args[0], "Expense Entry")
        self.assertEqual(
            calls[1].kwargs["filters"]["status"], "Paid"
        )

    def test_query_date_filters(self):
        self.request()

        calls = self.mock_frappe.get_list.call_args_list
        expected = [
            "between", ["2026-12-01", "2026-12-31"]
        ]

        self.assertEqual(
            calls[0].kwargs["filters"]["income_date"],
            expected,
        )

        self.assertEqual(
            calls[1].kwargs["filters"]["expense_date"],
            expected,
        )

    def test_query_category_filters(self):
        self.request(
            income_category="Salary",
            expense_category="Food",
        )

        calls = self.mock_frappe.get_list.call_args_list

        self.assertEqual(
            calls[0].kwargs["filters"]["income_category"],
            "Salary",
        )

        self.assertEqual(
            calls[1].kwargs["filters"]["expense_category"],
            "Food",
        )

    def test_invalid_category_filter(self):
        for value in (123, [], {}, "   "):
            with self.subTest(value=value):
                with self.assertRaises(frappe.ValidationError):
                    self.request(income_category=value)

        self.mock_frappe.get_list.assert_not_called()

    def test_category_normalization(self):
        result = self.request(
            income_category=" Salary ",
            expense_category=" Food ",
        )

        calls = self.mock_frappe.get_list.call_args_list

        self.assertEqual(
            calls[0].kwargs["filters"]["income_category"],
            "Salary",
        )
        self.assertEqual(
            calls[1].kwargs["filters"]["expense_category"],
            "Food",
        )
        self.assertEqual(result["income_category"], "Salary")
        self.assertEqual(result["expense_category"], "Food")

    def test_empty_category_filters(self):
        result = self.request(
            income_category="",
            expense_category="",
        )

        calls = self.mock_frappe.get_list.call_args_list

        self.assertNotIn(
            "income_category", calls[0].kwargs["filters"]
        )
        self.assertNotIn(
            "expense_category", calls[1].kwargs["filters"]
        )
        self.assertIsNone(result["income_category"])
        self.assertIsNone(result["expense_category"])

    def test_invalid_expense_category_before_queries(self):
        for value in (123, [], {}, True, "   "):
            with self.subTest(value=value):
                with self.assertRaises(frappe.ValidationError):
                    self.request(
                        income_category="Salary",
                        expense_category=value,
                    )

                self.mock_frappe.get_list.assert_not_called()

    def test_omitted_category_filters(self):
        result = self.request()

        calls = self.mock_frappe.get_list.call_args_list

        self.assertNotIn(
            "income_category", calls[0].kwargs["filters"]
        )
        self.assertNotIn(
            "expense_category", calls[1].kwargs["filters"]
        )
        self.assertIsNone(result["income_category"])
        self.assertIsNone(result["expense_category"])

    def test_query_record_limit(self):
        self.request()

        for call in self.mock_frappe.get_list.call_args_list:
            self.assertEqual(
                call.kwargs["limit_page_length"], 10001
            )

    def test_excessive_record_count(self):
        self.mock_frappe.get_list.return_value = [
            {}
        ] * 10001

        with self.assertRaises(frappe.ValidationError):
            self.request()

    def test_financial_summary(self):
        self.mock_frappe.get_list.side_effect = [
            [{
                "income_date": "2026-12-01",
                "income_category": "Salary",
                "amount": "50000.25",
                "status": "Received",
            }],
            [{
                "expense_date": "2026-12-05",
                "expense_category": "Food",
                "amount": "5000.20",
                "status": "Paid",
            }],
        ]

        result = self.request()

        self.assertEqual(
            Decimal(result["net_cash_flow"]),
            Decimal("45000.05"),
        )

        self.assertEqual(result["income_count"], 1)
        self.assertEqual(result["expense_count"], 1)

    def test_invalid_transaction_data(self):
        self.mock_frappe.get_list.side_effect = [
            [{
                "income_date": "2026-12-01",
                "income_category": "Salary",
                "amount": "NaN",
                "status": "Received",
            }],
            [],
        ]

        with self.assertRaises(frappe.ValidationError):
            self.request()


if __name__ == "__main__":
    unittest.main()
