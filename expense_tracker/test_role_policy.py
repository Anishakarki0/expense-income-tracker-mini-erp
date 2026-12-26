"""Automated tests for financial role authorization."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import frappe

from expense_tracker import role_policy


class TestRolePolicy(unittest.TestCase):

    def setUp(self):
        self.session = SimpleNamespace(
            user="finance-test@example.com"
        )

        patches = [
            patch.object(
                role_policy.frappe,
                "session",
                self.session,
            ),
            patch.object(
                role_policy.frappe,
                "get_roles",
                return_value=[],
            ),
            patch.object(
                role_policy,
                "_",
                side_effect=lambda message: message,
            ),
            patch.object(
                role_policy.frappe,
                "throw",
                side_effect=lambda message, exc: (
                    self.raise_error(message, exc)
                ),
            ),
        ]

        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)

    @staticmethod
    def raise_error(message, exc):
        raise exc(message)

    def test_administrator_allowed(self):
        self.session.user = "Administrator"
        self.assertTrue(
            role_policy.can_finalize_transactions()
        )

    def test_system_manager_allowed(self):
        frappe.get_roles.return_value = ["System Manager"]
        self.assertTrue(
            role_policy.can_finalize_transactions()
        )

    def test_finance_manager_allowed(self):
        frappe.get_roles.return_value = [
            "Expense Tracker Manager"
        ]
        self.assertTrue(
            role_policy.can_finalize_transactions()
        )

    def test_finance_user_denied(self):
        frappe.get_roles.return_value = [
            "Expense Tracker User"
        ]
        self.assertFalse(
            role_policy.can_finalize_transactions()
        )

    def test_finance_viewer_denied(self):
        frappe.get_roles.return_value = [
            "Expense Tracker Viewer"
        ]
        self.assertFalse(
            role_policy.can_finalize_transactions()
        )

    def test_unrelated_roles_denied(self):
        frappe.get_roles.return_value = [
            "Accounts Manager",
            "Accounts User",
            "Desk User",
        ]
        self.assertFalse(
            role_policy.can_finalize_transactions()
        )

    def test_no_roles_denied(self):
        self.assertFalse(
            role_policy.can_finalize_transactions()
        )

    def test_guest_denied(self):
        self.session.user = "Guest"
        frappe.get_roles.return_value = ["System Manager"]

        self.assertFalse(
            role_policy.can_finalize_transactions()
        )

    def test_missing_user_denied(self):
        self.session.user = None
        self.assertFalse(
            role_policy.can_finalize_transactions()
        )

    def test_multiple_roles_manager_allowed(self):
        frappe.get_roles.return_value = [
            "Expense Tracker User",
            "Expense Tracker Manager",
            "Desk User",
        ]
        self.assertTrue(
            role_policy.can_finalize_transactions()
        )

    def test_authorized_operation_allowed(self):
        frappe.get_roles.return_value = [
            "Expense Tracker Manager"
        ]
        role_policy.require_finalization_permission()

    def test_unauthorized_operation_rejected(self):
        frappe.get_roles.return_value = [
            "Expense Tracker User"
        ]

        with self.assertRaises(frappe.PermissionError):
            role_policy.require_finalization_permission()


if __name__ == "__main__":
    unittest.main()
