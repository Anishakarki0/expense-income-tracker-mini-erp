"""Shared validation for income and expense transactions."""

from decimal import Decimal, InvalidOperation

import frappe
from frappe import _
from frappe.utils import getdate

from expense_tracker.role_policy import (
    require_finalization_permission,
)


TRANSACTION_RULES = {
    "Expense Entry": {
        "date_field": "expense_date",
        "category_field": "expense_category",
        "statuses": ("Draft", "Paid", "Cancelled"),
        "settled_status": "Paid",
    },
    "Income Entry": {
        "date_field": "income_date",
        "category_field": "income_category",
        "statuses": ("Draft", "Received", "Cancelled"),
        "settled_status": "Received",
    },
}


def validate_transaction(doc):
    """Validate common transaction fields before saving."""

    rules = TRANSACTION_RULES.get(doc.doctype)

    if not rules:
        frappe.throw(_("Unsupported transaction type."))

    transaction_date = doc.get(rules["date_field"])

    if not transaction_date:
        frappe.throw(_("Transaction date is required."))

    try:
        getdate(transaction_date)
    except (ValueError, TypeError):
        frappe.throw(_("Invalid transaction date."))

    if not doc.get(rules["category_field"]):
        frappe.throw(_("Transaction category is required."))

    try:
        amount = Decimal(str(doc.get("amount")))
    except (InvalidOperation, ValueError, TypeError):
        frappe.throw(_("Enter a valid transaction amount."))

    if not amount.is_finite() or amount <= 0:
        frappe.throw(_("Amount must be greater than zero."))

    if not doc.status:
        doc.status = "Draft"

    if doc.status not in rules["statuses"]:
        frappe.throw(_("Invalid transaction status."))

    if (
        doc.status == rules["settled_status"]
        and not doc.payment_method
    ):
        frappe.throw(
            _("Payment method is required for settled transactions.")
        )

    if doc.is_new():
        if doc.status != "Draft":
            frappe.throw(
                _("New transactions must begin as drafts.")
            )

        doc.created_by_user = frappe.session.user
    else:
        previous = doc.get_doc_before_save()

        if previous is None:
            frappe.throw(_("Original transaction could not be verified."))

        if doc.created_by_user != previous.created_by_user:
            frappe.throw(_("Transaction creator cannot be changed."))

        if previous.status != "Draft":
            frappe.throw(
                _("Finalized transactions cannot be modified.")
            )

        if doc.status != previous.status:
            require_finalization_permission()


def validate_transaction_deletion(doc):
    """Preserve finalized financial records."""

    if doc.doctype not in TRANSACTION_RULES:
        frappe.throw(_("Unsupported transaction type."))

    if doc.status != "Draft":
        frappe.throw(
            _("Finalized transactions cannot be deleted.")
        )
