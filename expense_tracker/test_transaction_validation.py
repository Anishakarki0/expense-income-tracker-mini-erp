# Copyright (c) 2026, Anisha Karki and Contributors
# See license.txt

"""Automated tests for shared transaction validation."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import frappe

from expense_tracker.transaction_validation import validate_transaction


class TestTransactionValidation(unittest.TestCase):

    def make_doc(self, doctype, **overrides):
        prefix = "expense" if doctype == "Expense Entry" else "income"

        values = {
            "doctype": doctype,
            f"{prefix}_date": "2026-12-21",
            f"{prefix}_category": "Test Category",
            "amount": 1500,
            "status": "Draft",
            "payment_method": None,
            "created_by_user": "Guest",
        }

        values.update(overrides)

        doc = SimpleNamespace(**values)
        doc.get = lambda key: getattr(doc, key, None)
        doc.is_new = Mock(return_value=True)
        doc.get_doc_before_save = Mock(return_value=None)

        return doc

    def setUp(self):
        # Isolate translations from the Frappe site context.
        translation = patch(
            "expense_tracker.transaction_validation._",
            side_effect=lambda message: message,
        )

        translation.start()
        self.addCleanup(translation.stop)

        session = patch(
            "expense_tracker.transaction_validation.frappe.session",
            SimpleNamespace(user="Administrator"),
        )

        session.start()
        self.addCleanup(session.stop)

        def reject(message, *args, **kwargs):
            raise frappe.ValidationError(message)

        throw = patch(
            "expense_tracker.transaction_validation.frappe.throw",
            side_effect=reject,
        )

        throw.start()
        self.addCleanup(throw.stop)

    def test_valid_draft(self):
        for doctype in ("Expense Entry", "Income Entry"):
            with self.subTest(doctype=doctype):
                doc = self.make_doc(doctype)
                validate_transaction(doc)
                self.assertEqual(doc.status, "Draft")

    def test_missing_date(self):
        for doctype, field in (
            ("Expense Entry", "expense_date"),
            ("Income Entry", "income_date"),
        ):
            with self.subTest(doctype=doctype):
                doc = self.make_doc(doctype, **{field: None})

                with self.assertRaises(frappe.ValidationError):
                    validate_transaction(doc)

    def test_missing_category(self):
        for doctype, field in (
            ("Expense Entry", "expense_category"),
            ("Income Entry", "income_category"),
        ):
            with self.subTest(doctype=doctype):
                doc = self.make_doc(doctype, **{field: None})

                with self.assertRaises(frappe.ValidationError):
                    validate_transaction(doc)

    def test_invalid_amount(self):
        for doctype in ("Expense Entry", "Income Entry"):
            for amount in (0, -100, "NaN", "Infinity", None, "abc"):
                with self.subTest(doctype=doctype, amount=amount):
                    doc = self.make_doc(doctype, amount=amount)

                    with self.assertRaises(frappe.ValidationError):
                        validate_transaction(doc)

    def test_invalid_status(self):
        for doctype in ("Expense Entry", "Income Entry"):
            with self.subTest(doctype=doctype):
                doc = self.make_doc(doctype, status="Unknown")

                with self.assertRaises(frappe.ValidationError):
                    validate_transaction(doc)

    def test_default_status(self):
        for doctype in ("Expense Entry", "Income Entry"):
            with self.subTest(doctype=doctype):
                doc = self.make_doc(doctype, status=None)
                validate_transaction(doc)
                self.assertEqual(doc.status, "Draft")

    def test_settlement_requires_payment_method(self):
        for doctype, status in (
            ("Expense Entry", "Paid"),
            ("Income Entry", "Received"),
        ):
            with self.subTest(doctype=doctype):
                doc = self.make_doc(doctype, status=status)

                with self.assertRaises(frappe.ValidationError):
                    validate_transaction(doc)

    def test_valid_settlement(self):
        for doctype, status in (
            ("Expense Entry", "Paid"),
            ("Income Entry", "Received"),
        ):
            with self.subTest(doctype=doctype):
                doc = self.make_doc(
                    doctype,
                    status=status,
                    payment_method="Cash",
                )

                validate_transaction(doc)
                self.assertEqual(doc.status, status)

    def test_creator_assigned_on_creation(self):
        for doctype in ("Expense Entry", "Income Entry"):
            with self.subTest(doctype=doctype):
                doc = self.make_doc(doctype)
                validate_transaction(doc)

                self.assertEqual(
                    doc.created_by_user, "Administrator"
                )

    def test_original_creator_preserved(self):
        for doctype in ("Expense Entry", "Income Entry"):
            with self.subTest(doctype=doctype):
                doc = self.make_doc(
                    doctype,
                    created_by_user="Administrator",
                )

                doc.is_new.return_value = False
                doc.get_doc_before_save.return_value = (
                    SimpleNamespace(created_by_user="Administrator")
                )

                validate_transaction(doc)

                self.assertEqual(
                    doc.created_by_user, "Administrator"
                )

    def test_creator_modification_rejected(self):
        for doctype in ("Expense Entry", "Income Entry"):
            with self.subTest(doctype=doctype):
                doc = self.make_doc(doctype)

                doc.is_new.return_value = False
                doc.get_doc_before_save.return_value = (
                    SimpleNamespace(created_by_user="Administrator")
                )

                with self.assertRaises(frappe.ValidationError):
                    validate_transaction(doc)

    def test_missing_original_transaction_rejected(self):
        for doctype in ("Expense Entry", "Income Entry"):
            with self.subTest(doctype=doctype):
                doc = self.make_doc(doctype)
                doc.is_new.return_value = False

                with self.assertRaises(frappe.ValidationError):
                    validate_transaction(doc)
